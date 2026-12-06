"""G2.0 local RTL execution adapter; separate from the non-dispatching G1 governor.

Only runs explicitly allowlisted tool binaries, against file-hash-pinned inputs,
inside a supplied isolated working directory. No shell, GitHub, or network actions.
Test-run execution is NOT a production dispatch authorization or trusted custody.
"""
from __future__ import annotations
import hashlib
import copy
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from typing import Any, Dict, List

class RunnerError(RuntimeError): pass

_ALLOWED = {'iverilog', 'vvp', 'yosys', 'verilator'}

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(65536), b''):
            h.update(block)
    return h.hexdigest()

def tool_inventory() -> Dict[str, Dict[str, Any]]:
    """Actual host detection. Never imply unavailable tools executed."""
    return {name: {'available': (path := shutil.which(name)) is not None,
                   'path': path} for name in sorted(_ALLOWED)}

def _safe_rel(value: str) -> Path:
    if not isinstance(value, str) or not value or '\\' in value:
        raise RunnerError('Invalid relative path')
    path = Path(value)
    if path.is_absolute() or any(p in ('..', '') for p in path.parts):
        raise RunnerError('Path traversal or absolute path is forbidden')
    return path

def _pinned_source(workspace: Path, file_name: str, digest: str) -> Path:
    path = workspace / _safe_rel(file_name)
    if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(workspace.resolve()):
        raise RunnerError('Untrusted or missing input file')
    if not re.fullmatch('[0-9a-f]{64}', digest) or sha256_file(path) != digest:
        raise RunnerError('Input hash mismatch')
    return path

def execute_test_run(workspace: str | Path, manifest: Dict[str, Any], *,
                     permitted_tool_paths: Dict[str, str] | None = None,
                     timeout_s: int = 20, work_package: Dict[str, Any] | None = None) -> Dict[str, Any]:
    """Run lint/sim/synthesis commands locally, never a shell command.

    Manifest requires a G1-reviewed *test-only* acknowledgment. It cannot attest
    production authorization. Exact command templates are runner owned, not user
    supplied. `permitted_tool_paths` enables isolated test stubs explicitly;
    results from such runs MUST be labeled `TEST_STUB` and cannot be qualified.
    """
    workspace = Path(workspace).resolve()
    if not workspace.is_dir() or workspace.is_symlink():
        raise RunnerError('Missing or unsafe workspace')
    if manifest.get('execution_class') != 'NON_DISPATCHING_RESEARCH_TEST' or manifest.get('governor_test_ack') is not True:
        raise RunnerError('Explicit non-dispatching G1 test acknowledgment required')
    required = {'rtl', 'testbench', 'rtl_sha256', 'testbench_sha256', 'sds_revision',
                'sds_engineering_digest', 'stage_contract_digest', 'scope_fingerprint'}
    if not required.issubset(manifest) or not all(manifest.get(x) for x in required - {'sds_revision'}):
        raise RunnerError('Incomplete SDS-pinned input manifest')
    if not isinstance(work_package, dict) or work_package.get('format') != 'silicana-sds-work-package-definition-v0.1':
        raise RunnerError('Canonical SDS work package required')
    source = work_package.get('source') or {}
    expected = {'sds_revision': source.get('revision'),
                'sds_engineering_digest': source.get('engineering_digest'),
                'scope_fingerprint': source.get('scope_fingerprint')}
    for key, val in expected.items():
        if manifest.get(key) != val:
            raise RunnerError('Work-package pin mismatch: ' + key)
    if not isinstance(work_package.get('package_digest'), str) or not work_package['package_digest']:
        raise RunnerError('Missing pinned work-package digest')
    from engineering import sha256_hex
    unsigned_package = {k: v for k, v in work_package.items() if k != 'package_digest'}
    if sha256_hex(unsigned_package) != work_package['package_digest']:
        raise RunnerError('Work-package content digest invalid')
    if manifest.get('work_package_digest') != work_package['package_digest']:
        raise RunnerError('Work-package digest mismatch')
    if (work_package.get('governance') or {}).get('state') != 'SPECIFICATION_ELIGIBLE':
        raise RunnerError('SDS specification not eligible for even bounded test-run projection')
    if type(manifest['sds_revision']) is not int:
        raise RunnerError('Invalid SDS revision')
    for key in ('sds_engineering_digest', 'stage_contract_digest', 'scope_fingerprint'):
        if not re.fullmatch('[0-9a-f]{64}', str(manifest[key])):
            raise RunnerError('Invalid SDS fingerprint/digest')
    rtl = _pinned_source(workspace, manifest['rtl'], manifest['rtl_sha256'])
    tb = _pinned_source(workspace, manifest['testbench'], manifest['testbench_sha256'])
    if rtl.suffix != '.v' or tb.suffix != '.v':
        raise RunnerError('Only pinned Verilog .v inputs are supported')
    overrides = permitted_tool_paths or {}
    if set(overrides) - _ALLOWED:
        raise RunnerError('Unknown binary override')
    for name, path in overrides.items():
        if not Path(path).is_file() or not os.access(path, os.X_OK):
            raise RunnerError('Tool binary override missing or not executable')
    evidence_dir = workspace / 'g2_evidence'
    if evidence_dir.exists():
        raise RunnerError('Evidence directory already exists; refuse overwrite')
    evidence_dir.mkdir(mode=0o700)
    commands = [
        ('compile', 'iverilog', ['-g2012', '-Wall', '-s', 'tb_dma', '-o', 'sim.out', str(rtl), str(tb)]),
        ('simulate', 'vvp', [str(evidence_dir / 'sim.out')]),
        ('synthesis', 'yosys', ['-Q', '-T', '-p', f'read_verilog {rtl}; hierarchy -check -top dma_controller; proc; opt; check -assert; synth -top dma_controller; stat'])
    ]
    # No source paths containing whitespace/semicolon or Yosys command characters.
    if any(any(c in str(p) for c in ';\n\r\"\'') for p in (rtl, tb)):
        raise RunnerError('Unsafe source path for embedded Yosys command')
    results=[]
    for label, tool, args in commands:
        if label == 'simulate' and (not results or results[-1]['status'] != 'PASS'):
            results.append({'step':label,'tool':tool,'status':'SKIPPED','reason':'compile did not pass'});continue
        target = overrides.get(tool) or shutil.which(tool)
        if not target:
            results.append({'step':label,'tool':tool,'status':'UNAVAILABLE','reason':'tool not installed'});continue
        if label=='simulate' and not (evidence_dir / 'sim.out').exists():
            results.append({'step':label,'tool':tool,'status':'BLOCKED','reason':'missing compiled simulation binary'});continue
        command = [target]+args
        if label=='compile': command[command.index('sim.out')] = str(evidence_dir / 'sim.out')
        try:
            run=subprocess.run(command,cwd=workspace,capture_output=True,text=True,
                               timeout=timeout_s,check=False,env={'PATH':'/usr/bin:/bin','HOME':str(workspace)})
            status = 'PASS' if run.returncode==0 else 'FAIL'
            stdout=run.stdout; stderr=run.stderr; rc=run.returncode
        except subprocess.TimeoutExpired as exc:
            status='TIMEOUT';stdout=str(exc.stdout or '');stderr=str(exc.stderr or '');rc=None
        out_path=evidence_dir / f'{label}.stdout.log';err_path=evidence_dir / f'{label}.stderr.log'
        out_path.write_text(stdout);err_path.write_text(stderr)
        results.append({'step':label,'tool':tool,'tool_path':target,'status':status,
                        'exit_code':rc,'stdout_sha256':sha256_file(out_path),
                        'stderr_sha256':sha256_file(err_path)})
    # A PASS on any tool is never sufficient to claim a verified tool chain.
    complete=all(x['status']=='PASS' for x in results)
    stubbed=bool(overrides)
    report={'schema':'SILICANA_G2_RESEARCH_REPORT_v0.1',
            'execution_class':'TEST_STUB' if stubbed else 'LOCAL_UNTRUSTED_RUN',
            'sds_pins':{k:manifest[k] for k in ('sds_revision','sds_engineering_digest','scope_fingerprint','stage_contract_digest','work_package_digest')},
            'inputs':{k:manifest[k] for k in ('rtl','rtl_sha256','testbench','testbench_sha256')},
            'steps':results,'technical_checks_passed':complete and not stubbed,
            'governor_accepted':False,'merge_eligible':False,
            'limitations':['No qualified runner identity, secure key custody or G1-approved release',
                           'No physical timing/PPA signoff; synthesis is technology independent']}
    report_path=evidence_dir/'run_report.json'
    report_path.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    report['report_sha256']=sha256_file(report_path)
    return report

def make_pr_scorecard(run_report: Dict[str, Any]) -> Dict[str, Any]:
    steps={x['step']:x['status'] for x in run_report['steps']}
    technical=run_report['technical_checks_passed'] is True
    return {'schema':'SILICANA_G2_PR_SCORECARD_v0.1','check_results':steps,
            'technical_pass':technical,'human_review':'PENDING',
            'sds_gate_qualified':False,'merge_eligible':False,
            'reason':'G1 governed evidence acceptance and reviewer authority not established',
            'report_sha256':run_report['report_sha256']}
