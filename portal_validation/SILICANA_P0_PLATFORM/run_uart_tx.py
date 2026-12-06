#!/usr/bin/env python3
"""SILICANA public UART TX research-only SDS -> NVIDIA proposal experiment.

This does not authorize implementation, launch a Governor activity, execute
generated code, or claim semantic qualification. No customer data is sent.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
from pathlib import Path
import sys
import urllib.error
import urllib.request


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / 'sds-core' / 'src'))

from contract_completeness import evaluate_implementation_completeness  # noqa: E402
from engineering_units import check_eu_elaboration_surface  # noqa: E402
from unified_sds import validate  # noqa: E402


SDS_FILE = HERE / 'uart_tx_sds.json'
MODEL = 'nvidia/nemotron-3.5-lightning-30b-a3b'
API_URL = 'https://integrate.api.nvidia.com/v1/chat/completions'
SCOPE = 'EU:UART_TX'
PROJECT = 'PUBLIC-OPENTITAN-UART-TX-RESEARCH'
REQUIREMENTS = ('REQ:TX_FRAME', 'REQ:TX_PARITY', 'REQ:TX_FIFO',
                'REQ:TX_DISABLE', 'REQ:TX_DONE', 'REQ:TX_STATUS')
TEST_VECTORS = ((0xA5, 'none'), (0x00, 'odd'), (0xFF, 'even'),
                (0x35, 'odd'), (0x7F, 'even'))
OUTPUT_DIR = HERE / 'results'


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def canonical_hash(value: object) -> str:
    return digest(json.dumps(value, sort_keys=True, separators=(',', ':')).encode())


def golden_frame(byte: int, parity: str) -> str:
    """Independent plain-UART serial oracle derived from the public SDS."""
    if not 0 <= byte <= 255 or parity not in ('none', 'odd', 'even'):
        raise ValueError('INVALID_TEST_VECTOR')
    bits = [(byte >> i) & 1 for i in range(8)]
    output = '0' + ''.join(str(bit) for bit in bits)
    if parity != 'none':
        parity_bit = (sum(bits) % 2) if parity == 'even' else (1 - sum(bits) % 2)
        output += str(parity_bit)
    return output + '1'


def load_sds() -> dict:
    return json.loads(SDS_FILE.read_text())


def check_fixed_public_scope(sds: dict) -> None:
    if sds.get('project_id') != PROJECT or sds.get('schema_version') != 'silicana-sds-v0.5':
        raise ValueError('ONLY_FIXED_PUBLIC_SDS_ALLOWED')
    catalog = sds.get('source_catalog') or []
    expected = {'OT-THEORY', 'OT-INTERFACES'}
    if {x.get('id') for x in catalog} != expected or any(
        not x.get('locator', '').startswith('https://opentitan.org/earlgrey_1.0.0/')
        for x in catalog
    ):
        raise ValueError('UNAPPROVED_SOURCE_CATALOG')
    if sds.get('authorizations') != {
        'customer_approved': False, 'engineering_implementation': False,
        'dmc_dispatch': False, 'release_approved': False,
    }:
        raise ValueError('RESEARCH_DOCUMENT_CANNOT_CLAIM_AUTHORITY')
    if len([n for n in sds.get('nodes', []) if n.get('kind') == 'ENGINEERING_UNIT']) != 1:
        raise ValueError('SINGLE_EU_ONLY')
    eu = next(n for n in sds['nodes'] if n.get('kind') == 'ENGINEERING_UNIT')
    if eu.get('id') != SCOPE or set(eu['data'].get('requirement_refs', [])) != set(REQUIREMENTS):
        raise ValueError('UNEXPECTED_EU_OR_REQUIREMENT_SET')


def preflight(sds: dict) -> dict:
    """Two separate truths: EU feasibility and global unapproved SDS blockers."""
    check_fixed_public_scope(sds)
    issues = validate(sds)
    errors = [i for i in issues if i['severity'] == 'ERROR']
    global_blockers = [i for i in issues if i['severity'] == 'BLOCKER']
    completeness = evaluate_implementation_completeness(sds, [SCOPE])
    eu_issues = check_eu_elaboration_surface(sds, [SCOPE])

    broken = copy.deepcopy(sds)
    next(n for n in broken['nodes'] if n['id'] == SCOPE)['data']['requirement_refs'] = []
    broken_issues = check_eu_elaboration_surface(broken, [SCOPE])
    broken_complete = evaluate_implementation_completeness(broken, [SCOPE])
    negative_control_pass = (
        not broken_complete.ok_for_implementation()
        and any(x['code'] == 'EU_REQUIREMENTS_MISSING' for x in broken_issues)
    )

    eligible_for_research_only = (not errors and completeness.ok_for_implementation()
                                  and not eu_issues and negative_control_pass)
    return {
        'schema_errors': errors,
        'global_sds_blockers': global_blockers,
        'eu_implementation_completeness': completeness.ok_for_implementation(),
        'eu_elaboration_blockers': eu_issues,
        'negative_control_incomplete_eu_rejected': negative_control_pass,
        'research_only_preflight_pass': eligible_for_research_only,
        'production_implementation_authorized': False,
        'note': ('Global source-pin/coverage/customer-authority blockers are intentionally '
                 'retained. EU-level positive/negative checks permit a research proposal '
                 'only, never production dispatch or signoff.'),
    }


def project_model_packet(sds: dict) -> dict:
    """Read-only projection from canonical SDS, never a second editable spec."""
    by = {n['id']: n for n in sds['nodes']}
    eu = by[SCOPE]
    data = eu['data']
    ids = sorted({SCOPE, *data['scope']['owns_refs'], *data['requirement_refs'],
                  *data['interface_refs'], *data['constraint_refs']})
    packet = {
        'format': 'silicana-eu-work-packet-research-v0.1',
        'sds_schema_version': sds['schema_version'],
        'sds_project_id': sds['project_id'],
        'sds_revision': sds['revision'],
        'scope_node_id': SCOPE,
        'nodes': [{k: by[nid][k] for k in ('id', 'kind', 'name', 'status', 'data')} for nid in ids],
        'source_reference_urls_included': False,
        'reference_rtl_included': False,
        'authority': 'PROPOSAL_ONLY',
    }
    packet['projection_sha256'] = canonical_hash(packet)
    return packet


def model_prompt(packet: dict) -> str:
    return (
        'You are a digital microarchitecture research assistant. The following is '
        'a bounded canonical SDS work packet for ONE UART transmit Engineering Unit. '
        'Produce an IMPLEMENTABLE PROPOSAL, not a paraphrase or a claim of approval. '
        'You have no reference RTL, no test results and no authority. Do not assume '
        'undocumented behavior; identify out-of-scope decisions and open questions. '
        'Return ONE JSON object, no Markdown, with EXACT top-level keys: '
        'format, authority, scope_node_id, design_blocks, fsm, requirement_trace, '
        'frame_vectors, assumptions, open_questions, verification_plan. '
        'format must be silicana-microarch-proposal-research-v0.1 and authority '
        'PROPOSAL_ONLY. design_blocks is an array of objects with id and purpose. '
        'fsm is an object containing states (array of {id,description}) and transitions '
        '(array of {from,to,guard,action}). requirement_trace is an array of '
        '{requirement_id,implementation_blocks,verification_obligation} covering '
        'every REQ in the packet; implementation_blocks must refer to design_blocks IDs. '
        'frame_vectors is an array of {byte,parity,bits} for EXACT cases '
        '(165,none), (0,odd), (255,even), (53,odd), (127,even). bits is a string '
        'of 0/1 levels for start, 8 LSB-first data, optional parity, stop. '
        'assumptions and open_questions are arrays of nonempty strings. '
        'verification_plan is an array of {requirement_id,check} covering all REQs. '
        'Explain arbitration, FIFO depletion vs final stop-bit completion, and '
        'parity enable/disable in block purposes or FSM actions. Treat reset '
        'polarity, FIFO-full write semantics and config changes mid-frame as '
        'unresolved if not constrained by the packet. '
        '\nCANONICAL SDS PROJECTION (no reference RTL):\n'
        + json.dumps(packet, sort_keys=True)
    )


def assess_proposal(result: object) -> dict:
    """Machine preflight only; never equated with semantic or RTL qualification."""
    checks = {}
    if not isinstance(result, dict):
        return {'checks': {'json_object': False}, 'mechanical_pass': False,
                'engineering_qualified': False, 'reference_rtl_compared': False}
    checks['format'] = result.get('format') == 'silicana-microarch-proposal-research-v0.1'
    checks['proposal_only'] = result.get('authority') == 'PROPOSAL_ONLY'
    checks['scope'] = result.get('scope_node_id') == SCOPE
    blocks = result.get('design_blocks')
    block_ids = set()
    if isinstance(blocks, list):
        block_ids = {b['id'] for b in blocks if isinstance(b, dict)
                     and isinstance(b.get('id'), str) and b.get('id') and
                     isinstance(b.get('purpose'), str) and b.get('purpose').strip()}
    checks['blocks_defined'] = bool(block_ids) and len(block_ids) == len(blocks or [])
    fsm = result.get('fsm') or {}
    states = fsm.get('states') if isinstance(fsm, dict) else None
    transitions = fsm.get('transitions') if isinstance(fsm, dict) else None
    checks['fsm_described'] = (isinstance(states, list) and len(states) >= 3
        and all(isinstance(x, dict) and x.get('id') and x.get('description') for x in states)
        and isinstance(transitions, list) and len(transitions) >= 3
        and all(isinstance(x, dict) and all(x.get(k) for k in ('from','to','guard','action'))
                for x in transitions))

    rows = result.get('requirement_trace')
    refs = set()
    rows_well_formed = isinstance(rows, list)
    if rows_well_formed:
        for row in rows:
            if not isinstance(row, dict):
                rows_well_formed = False
                break
            refs.add(row.get('requirement_id'))
            if (not isinstance(row.get('requirement_id'), str)
                    or not isinstance(row.get('implementation_blocks'), list)
                    or not row['implementation_blocks']
                    or any(not isinstance(x, str) for x in row['implementation_blocks'])
                    or not set(row['implementation_blocks']) <= block_ids
                    or not isinstance(row.get('verification_obligation'), str)
                    or not row['verification_obligation'].strip()):
                rows_well_formed = False
                break
    checks['traceability_complete'] = rows_well_formed and refs == set(REQUIREMENTS) and len(rows) == len(REQUIREMENTS)

    plan = result.get('verification_plan')
    checks['verification_plan_complete'] = (
        isinstance(plan, list) and len(plan) == len(REQUIREMENTS)
        and all(isinstance(x, dict) and x.get('check') for x in plan)
        and {x.get('requirement_id') for x in plan if isinstance(x, dict)} == set(REQUIREMENTS)
    )
    vectors = result.get('frame_vectors')
    found = {}
    valid_shapes = isinstance(vectors, list) and len(vectors) == len(TEST_VECTORS)
    if valid_shapes:
        for v in vectors:
            if (not isinstance(v, dict) or not isinstance(v.get('byte'), int)
                or isinstance(v.get('byte'), bool) or v.get('parity') not in ('none','odd','even')
                or not isinstance(v.get('bits'), str) or set(v['bits']) - {'0','1'}):
                valid_shapes = False
                break
            found[(v['byte'], v['parity'])] = v['bits']
    checks['golden_frame_vectors_match'] = (valid_shapes
        and len(found) == len(TEST_VECTORS)
        and all(found.get(k) == golden_frame(*k) for k in TEST_VECTORS))
    for name in ('assumptions', 'open_questions'):
        field = result.get(name)
        checks[name + '_recorded'] = (isinstance(field, list)
            and all(isinstance(x, str) and x.strip() for x in field))
    return {
        'checks': checks,
        'mechanical_pass': all(checks.values()),
        'engineering_qualified': False,
        'reference_rtl_compared': False,
        'generated_design_simulated': False,
        'decision': 'PENDING_INDEPENDENT_ENGINEERING_REVIEW',
        'note': ('Frame vectors check declarative output against independent UART '
                 'oracle, NOT the behavior of an executable proposed FSM/RTL. '
                 'No behavioral simulation/formal proof or RTL comparison has run.'),
    }


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, sort_keys=True, indent=2) + '\n')


def run_api(prompt: str) -> tuple[int, object]:
    if os.getenv('SILICANA_NVIDIA_RESEARCH_ENABLED') != '1':
        raise RuntimeError('RESEARCH_OPT_IN_REQUIRED')
    key = os.getenv('NVIDIA_API_KEY', '')
    if not key.startswith('nvapi-') or any(c.isspace() for c in key):
        raise RuntimeError('NVIDIA_KEY_MISSING_OR_MALFORMED')
    body = {
        'model': MODEL,
        'messages': [{'role': 'user', 'content': prompt}],
        'max_tokens': 4096,
        'chat_template_kwargs': {'enable_thinking': False},
    }
    request = urllib.request.Request(API_URL, data=json.dumps(body).encode(),
            headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'},
            method='POST')
    with urllib.request.urlopen(request, timeout=120) as resp:
        return resp.status, json.load(resp)


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--preflight', action='store_true')
    mode.add_argument('--run', action='store_true')
    args = parser.parse_args()

    sds = load_sds()
    pre = preflight(sds)
    save_json(OUTPUT_DIR / 'preflight.json', pre)
    print('SDS errors:', len(pre['schema_errors']))
    print('Research EU preflight:', 'PASS' if pre['research_only_preflight_pass'] else 'FAIL')
    print('Incomplete EU negative control:', 'PASS' if pre['negative_control_incomplete_eu_rejected'] else 'FAIL')
    print('Global SDS blockers (not waived):', len(pre['global_sds_blockers']))
    if not pre['research_only_preflight_pass']:
        return 2
    if args.preflight:
        print('No external model call made. No production authority granted.')
        return 0

    packet = project_model_packet(sds)
    prompt = model_prompt(packet)
    receipt = {'scope': SCOPE, 'model': MODEL,
               'sds_file_sha256': digest(SDS_FILE.read_bytes()),
               'work_packet_sha256': canonical_hash(packet),
               'prompt_sha256': digest(prompt.encode()),
               'source_reference_urls_in_model_prompt': False,
               'reference_rtl_in_model_prompt': False,
               'unreviewed': True, 'authority': 'PROPOSAL_ONLY'}
    save_json(OUTPUT_DIR / 'work_packet.json', packet)
    save_json(OUTPUT_DIR / 'request_receipt.json', receipt)
    try:
        status, response = run_api(prompt)
        raw = response.get('choices', [{}])[0].get('message', {}).get('content')
        if not isinstance(raw, str) or not raw.strip() or len(raw) > 200000:
            raise ValueError('EMPTY_OR_OVERSIZED_MODEL_CONTENT')
        save_json(OUTPUT_DIR / 'model_response.json', {'http_status': status,
            'raw_model_output': raw, 'output_sha256': digest(raw.encode())})
        cleaned = raw.strip()
        if cleaned.startswith('```'):
            cleaned = cleaned.split('\n', 1)[1].rsplit('```', 1)[0].strip()
        proposal = json.loads(cleaned)
        save_json(OUTPUT_DIR / 'microarch_proposal_unreviewed.json', proposal)
        assessment = assess_proposal(proposal)
        save_json(OUTPUT_DIR / 'independent_verification_report.json', assessment)
        print('NVIDIA HTTP status:', status)
        print('Proposal mechanical preflight:', 'PASS' if assessment['mechanical_pass'] else 'FAIL')
        print('Engineering / RTL signoff: NOT PERFORMED')
        print('Evidence in:', OUTPUT_DIR)
        return 0 if assessment['mechanical_pass'] else 3
    except (urllib.error.HTTPError, urllib.error.URLError, ValueError, KeyError,
            IndexError, RuntimeError, TimeoutError) as error:
        # No retries. Never log Authorization headers, key or request object.
        code = error.code if isinstance(error, urllib.error.HTTPError) else None
        save_json(OUTPUT_DIR / 'independent_verification_report.json', {
            'outcome': 'FAIL_OR_INCONCLUSIVE', 'http_status': code,
            'failure_type': type(error).__name__,
            'engineering_qualified': False, 'reference_rtl_compared': False,
            'note': 'No automatic retries; inspect public inputs and failure locally.'})
        print('Run failed/inconclusive:', type(error).__name__,
              f'(HTTP {code})' if code else '')
        return 4


if __name__ == '__main__':
    raise SystemExit(main())
