"""I2.5: source-bound, opt-in semiconductor contract-profile validation.

Extends the existing canonical SDS nodes, without a parallel source of truth.
This validates *declared contract shape* and applicability, not physical correctness,
independent evidence custody, or actual tool execution.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Optional

PROFILE = 'digital_subsystem_v1'
DOMAINS = ('power', 'cdc', 'rdc', 'dft', 'timing', 'performance',
           'security', 'interrupts', 'interconnect', 'qa')

@dataclass
class ProfileFinding:
    node_id: str
    area: str
    severity: str
    message: str

    def to_dict(self):
        return asdict(self)


def _text(x):
    return isinstance(x, str) and bool(x.strip())


def _pos(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 < x < float('inf')


def _pct(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool) and 0 <= x <= 100


def _records(x):
    return isinstance(x, list) and bool(x) and all(isinstance(y, dict) for y in x)


def _has(x, keys):
    return isinstance(x, dict) and all(_text(x.get(k)) for k in keys)


def _check(area: str, c: Dict[str, Any], nodes: Dict[str, Dict[str, Any]]) -> Optional[str]:
    if area == 'power':
        domains = c.get('domain_refs')
        if not isinstance(domains, list) or not domains or any(not _text(x) or nodes.get(x, {}).get('kind') != 'POWER_DOMAIN' for x in domains):
            return 'domain_refs must name existing POWER_DOMAIN nodes'
        if not _records(c.get('modes')) or not all(_has(m, ('mode', 'state')) and _pos(m.get('voltage_v')) for m in c['modes']):
            return 'modes require named mode/state and positive voltage_v'
        if not _text(c.get('isolation_policy_ref')):
            return 'isolation_policy_ref is required (policy may explicitly state no isolation needed)'
    elif area in ('cdc', 'rdc'):
        if c.get('assessment') == 'NO_CROSSINGS':
            if not _text(c.get('analysis_requirement_ref')):
                return 'NO_CROSSINGS needs a traceable analysis requirement; unverified assertion is insufficient'
        elif c.get('assessment') == 'CROSSINGS_PRESENT':
            crosses = c.get('crossings')
            if not _records(crosses) or not all(_has(x, ('source_domain_ref', 'destination_domain_ref', 'mitigation', 'verification_requirement_ref')) for x in crosses):
                return 'crossings require source/destination domains, mitigation and verification requirement'
            kind = 'CLOCK_DOMAIN' if area == 'cdc' else 'RESET_DOMAIN'
            for x in crosses:
                if any(nodes.get(x[k], {}).get('kind') != kind for k in ('source_domain_ref', 'destination_domain_ref')):
                    return f'crossing endpoints must reference existing {kind} nodes'
        else:
            return 'assessment must be NO_CROSSINGS or CROSSINGS_PRESENT, with supporting obligations'
    elif area == 'dft':
        if not (_has(c, ('strategy', 'verification_requirement_ref')) and _pct(c.get('coverage_target_percent'))):
            return 'strategy, coverage_target_percent [0,100], verification_requirement_ref required'
    elif area == 'timing':
        if not _has(c, ('clock_ref', 'constraint_artifact_ref', 'timing_check_requirement_ref')):
            return 'clock_ref, constraint_artifact_ref, timing_check_requirement_ref required'
        if nodes.get(c['clock_ref'], {}).get('kind') not in ('CLOCK_DOMAIN', 'CLOCK_SOURCE'):
            return 'clock_ref must refer to an existing clock node'
        if not _pos(c.get('period_ns')):
            return 'positive period_ns required; no timing is inferred'
    elif area == 'performance':
        ms = c.get('measurements')
        if not _records(ms):
            return 'measurements list required'
        for m in ms:
            if not _has(m, ('metric', 'workload_ref', 'start_event', 'end_event', 'statistic', 'unit', 'acceptance_requirement_ref')) or not _pos(m.get('limit')):
                return 'each metric requires workload, event bounds, statistic, positive limit, unit and acceptance requirement'
            if m['statistic'] not in ('AVERAGE', 'P99', 'WORST_CASE', 'MAXIMUM', 'MINIMUM'):
                return 'statistic must identify exact measurement criterion'
    elif area == 'security':
        if not _has(c, ('threat_model_ref', 'access_control_policy_ref', 'verification_requirement_ref')):
            return 'threat_model_ref, access_control_policy_ref and verification_requirement_ref required'
    elif area == 'interrupts':
        if c.get('applicability') == 'NO_INTERRUPTS':
            if not _has(c, ('rationale', 'review_requirement_ref')):
                return 'NO_INTERRUPTS must have rationale and review requirement'
        elif c.get('applicability') == 'INTERRUPTS_PRESENT':
            routes = c.get('routes')
            if not _records(routes) or not all(_has(r, ('source_ref', 'target_ref', 'signal', 'verification_requirement_ref')) for r in routes):
                return 'interrupt routes require source/target, signal and verification requirement'
            for r in routes:
                if any(r[k] not in nodes for k in ('source_ref', 'target_ref')):
                    return 'interrupt source/target must be existing SDS nodes'
        else:
            return 'interrupt applicability must be explicit'
    elif area == 'interconnect':
        flows = c.get('flows')
        if not _records(flows) or not all(_has(f, ('source_ref', 'destination_ref', 'protocol', 'verification_requirement_ref')) and _pos(f.get('width_bits')) for f in flows):
            return 'flows require endpoints, protocol, positive width and verification requirement'
        for f in flows:
            if any(f[k] not in nodes for k in ('source_ref', 'destination_ref')):
                return 'flow endpoints must reference existing SDS nodes'
        if not _text(c.get('topology_ref')):
            return 'topology_ref required for fabric/NoC topology claims'
    elif area == 'qa':
        checks = c.get('checks')
        required = {'lint', 'cdc_rdc', 'synthesis_timing', 'functional', 'pr_scorecard'}
        if not isinstance(checks, dict) or not required <= set(checks):
            return f'checks must include {sorted(required)}'
        if any(not _has(checks[k], ('acceptance_requirement_ref', 'evidence_type', 'review_owner')) for k in required):
            return 'each QA check requires acceptance requirement, evidence type and review owner'
    return None


def _check_refs(contract: Dict[str, Any], nodes: Dict[str, Dict[str, Any]], sources: set) -> Optional[str]:
    """Enforce stable, existing references rather than invented document names."""
    def visit(x, path='contract'):
        if isinstance(x, dict):
            for key, val in x.items():
                if key.endswith('_ref'):
                    if not _text(val) or (val not in nodes and val not in sources):
                        return f'{path}.{key} must reference existing SDS node or source_catalog ID'
                elif key.endswith('_refs') and key not in ('source_refs',):
                    if not isinstance(val, list) or not val or any(not _text(v) or (v not in nodes and v not in sources) for v in val):
                        return f'{path}.{key} must reference existing SDS nodes or source_catalog IDs'
                else:
                    error = visit(val, f'{path}.{key}')
                    if error:
                        return error
        elif isinstance(x, list):
            for i, y in enumerate(x):
                error = visit(y, f'{path}[{i}]')
                if error:
                    return error
        return None
    return visit(contract)


def evaluate_contract_profiles(sds: Dict[str, Any], scope_node_ids: List[str]) -> List[ProfileFinding]:
    """Only profile-enabled scopes are checked; legacy scopes retain old semantics.

    Missing profile on a legacy scope means NOT ASSESSED, never 'full SDS complete'.
    Future extensible profiles require a separate normative lifecycle/review.
    """
    by = {n['id']: n for n in sds.get('nodes', [])}
    findings: List[ProfileFinding] = []
    sources = {s['id'] for s in sds.get('source_catalog', []) if isinstance(s, dict) and 'id' in s}
    for nid in sorted(set(scope_node_ids)):
        n = by.get(nid)
        if not n:
            findings.append(ProfileFinding(nid, 'profile', 'BLOCKER', 'Unknown scope node'))
            continue
        d = n.get('data') or {}
        profile = d.get('contract_profile')
        if profile is None:
            continue
        if profile != PROFILE:
            findings.append(ProfileFinding(nid, 'profile', 'BLOCKER', f'Unsupported contract profile {profile!r}; no silent fallback'))
            continue
        contracts = d.get('engineering_contracts')
        if not isinstance(contracts, dict):
            contracts = {}
        for area in DOMAINS:
            c = contracts.get(area)
            if not isinstance(c, dict) or not c:
                findings.append(ProfileFinding(nid, area, 'BLOCKER', f'{PROFILE}: missing {area} contract'))
                continue
            error = _check(area, c, by) or _check_refs(c, by, sources)
            findings.append(ProfileFinding(nid, area, 'BLOCKER' if error else 'SPECIFIED',
                                           error or 'Contract structure and references declared; independent qualification not established'))
        for extra in sorted(set(contracts) - set(DOMAINS)):
            findings.append(ProfileFinding(nid, 'profile', 'BLOCKER', f'Unsupported engineering contract domain {extra!r}'))
    return findings
