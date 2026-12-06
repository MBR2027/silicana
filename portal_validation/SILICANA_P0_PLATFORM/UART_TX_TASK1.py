#!/usr/bin/env python3
"""UART TX Task 1: public-SDS decomposition + DRAFT block contracts only.

Locked gate: UART_TX_TASK1_CONTRACT_GATE_v0.1. One opt-in NVIDIA request,
zero retries, zero SDS/RTL/Governor writes, zero automatic acceptance.

Run at the existing SILICANA_P0_PLATFORM project root:
    SILICANA_NVIDIA_RESEARCH_ENABLED=1 python UART_TX_TASK1.py --run
Or use --self-test for offline adversarial gate checks (no API call).
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import urllib.error


ROOT = Path(__file__).resolve().parent
TRIAL = ROOT / 'research' / 'uart_tx_trial'
RESULTS = TRIAL / 'results'
DEST = RESULTS / 'task1_decomposition'
GATE_VERSION = 'UART_TX_TASK1_CONTRACT_GATE_v0.1'
FORMAT = 'silicana-uart-tx-task1-decomposition-v0.1'
SCOPE = 'EU:UART_TX'
EXPECTED_PUBLIC_SDS_SHA256 = 'b4ad3e2deeaaf8f2fb303372323f896c75fb3a7c0be3ba7d638c5e6b8f9d7d33'
REQS = {'REQ:TX_FRAME', 'REQ:TX_PARITY', 'REQ:TX_FIFO',
        'REQ:TX_DISABLE', 'REQ:TX_DONE', 'REQ:TX_STATUS'}
IFS = {'IF:TX_WRITES', 'IF:TX_CONFIG', 'IF:BAUD', 'IF:TX_PIN', 'IF:TX_EVENTS'}
CONS = {'CON:TX_BIT_TIMING', 'CON:TX_FIFO_DEPTH'}
SEED_BLOCKS = {'BLOCK:TX_FIFO', 'BLOCK:TX_SERIALIZER'}
SERIALIZER_RULES = {
    'SER_IDLE_START', 'SER_EIGHT_LSB', 'SER_PARITY_DISABLED',
    'SER_PARITY_ODD_EVEN', 'SER_STOP_COMPLETION', 'SER_DISABLE_RESUME',
}
COMPOSITION_RULES = {
    'COMP_FIFO_TRANSFER', 'COMP_FINAL_STOP_TX_DONE',
    'COMP_TX_EMPTY_VS_DONE', 'COMP_DISABLE_RESUME', 'COMP_BAUD_BOUNDARY',
}
TOP_KEYS = {'format', 'authority', 'scope_node_id', 'blocks',
            'requirement_allocation', 'connections', 'interface_agreements',
            'composition_obligations', 'assumptions', 'open_questions'}


def sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def nonblank(x: object) -> bool:
    return isinstance(x, str) and bool(x.strip())


def nonblank_list(x: object, *, empty: bool = False) -> bool:
    return isinstance(x, list) and (bool(x) or empty) and all(nonblank(v) for v in x)


def unique_ids(rows: object, field: str = 'id') -> bool:
    return (isinstance(rows, list) and all(isinstance(x, dict) and nonblank(x.get(field)) for x in rows)
            and len({x[field] for x in rows}) == len(rows))


def save_json(path: Path, value: object) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def load_fixed_v1():
    path = TRIAL / 'run_uart_tx.py'
    if not path.is_file():
        raise RuntimeError('MISSING_RESEARCH_TRIAL_SCRIPT')
    # Exact path avoids an accidental root-level run_uart_tx.py shadowing it.
    spec = importlib.util.spec_from_file_location('uart_tx_task1_fixed_trial', path)
    if spec is None or spec.loader is None:
        raise RuntimeError('RESEARCH_TRIAL_IMPORT_FAILED')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def prompt_for(packet: dict) -> str:
    return (
        'TASK 1 ONLY. You are drafting a BOUNDED UART TX block decomposition and '
        'IP-grade behavioral contracts from the supplied canonical SDS projection. '
        'DO NOT create an FSM, RTL, pseudocode, frame bit vectors, reference RTL, '
        'implementation artifact, existing-IP binding, SDS update, qualification '
        'claim, or Governor decision. One compact VALID JSON object only: no '
        'Markdown and no prose outside JSON. DO NOT silently guess missing facts. '
        'The input SDS ALREADY CONTAINS seed BLOCK:TX_FIFO and BLOCK:TX_SERIALIZER; '
        'refine their boundaries and add only necessary DRAFT candidate BLOCKs, '
        'usually 2-4 total. Constraints (CON:*) are NOT blocks. TX baud NCO, '
        'receiver, bus decode and SoC clock/reset generation remain out of scope. '
        'This is a proposal, not newly accepted architecture.\n'
        'Return EXACT top-level keys: format, authority, scope_node_id, blocks, '
        'requirement_allocation, connections, interface_agreements, '
        'composition_obligations, assumptions, open_questions. '
        f'format={FORMAT}; authority=PROPOSAL_ONLY; scope_node_id={SCOPE}.\n'
        'blocks: array of {id,kind:"BLOCK",purpose,owns:[strings],excludes:[strings],'
        'requirement_refs:[SDS REQ IDs],interface_refs:[SDS IF IDs],'
        'constraint_refs:[SDS CON IDs],inputs:[signals],outputs:[signals],'
        'behavioral_rules:[rules],verification_obligations:[tests]}. '
        'Every signal={name,width,timing,semantics}. Every rule={id,when,guarantee}; '
        'every local test={id,rule_id,stimulus,expected}. Match each rule_id to a '
        'rule in the SAME block. Every block must have explicit exclusions, '
        'nonempty functional guarantees and locally checkable stimuli/expected results. '
        'Use consistent signal names between connections and block inputs/outputs.\n'
        'Serializer behavioral_rules MUST explicitly include these IDs, with '
        'substantive guarantees rather than label repetition: '
        'SER_IDLE_START (idle TX high, then start low), '
        'SER_EIGHT_LSB (exactly eight LSB-first data bits), '
        'SER_PARITY_DISABLED (data goes directly to stop, no parity bit), '
        'SER_PARITY_ODD_EVEN (odd/even calculation and ordering), '
        'SER_STOP_COMPLETION (full stop interval precedes completion), '
        'SER_DISABLE_RESUME (bytes queued while disabled begin after re-enable; '
        'mid-frame disable behavior remains explicitly unresolved if unspecified). '
        'Each MUST have a corresponding local verification_obligation. '
        'These are behavioral contracts, NOT FSM transitions.\n'
        'requirement_allocation: exactly six {requirement_id,owner_id}; '
        'each SDS requirement has EXACTLY one owning block or CU:UART, '
        'and block requirement_refs agree with allocation. The CU owns '
        'cross-block obligations, not an assumed implementation. '
        'Every SDS interface and constraint ID must be traced to at least one block.\n'
        'connections: every internal block-to-block link as {id,producer_block,'
        'producer_port,consumer_block,consumer_port,width,timing,protocol}; '
        'both ports must exist in their respective block signal lists. '
        'interface_agreements: one {connection_id,status,justification} '
        'for EVERY connection, with status AGREED, CONFLICT, or UNRESOLVED; '
        'do not declare agreement without matching widths/timing/protocol.\n'
        'composition_obligations: {id,concern,rule,verification}, with concern '
        'data/control/clock_reset. Cover these five IDs explicitly: '
        'COMP_FIFO_TRANSFER (exact dequeue/handshake), '
        'COMP_FINAL_STOP_TX_DONE (done after FINAL stop interval), '
        'COMP_TX_EMPTY_VS_DONE (FIFO empty differs from final-frame done), '
        'COMP_DISABLE_RESUME (queued data resumes), '
        'COMP_BAUD_BOUNDARY (tick-domain and timing contract; no invented CDC). '
        'These are FUTURE integration checks, not claims they passed.\n'
        'assumptions: array {id,status,statement,blocks_acceptance,used_as_contract_fact}; '
        'status ASSUMED or UNRESOLVED, bool fields; unresolved unknowns MUST '
        'have used_as_contract_fact=false. For example FIFO-full-write policy, '
        'reset polarity, and mid-frame config changes are UNRESOLVED if absent. '
        'Mark blocking unknowns with blocks_acceptance=true. '
        'open_questions: array {id,question,blocks_acceptance}; never assume '
        'a question is already answered. Keep scope small and JSON concise.\n'
        'CANONICAL READ-ONLY SDS PROJECTION (no reference RTL, no source URLs):\n'
        + json.dumps(packet, sort_keys=True, separators=(',', ':'))
    )


def gate(proposal: object) -> dict:
    """Six mechanical preflight gates; no semantic acceptance is automated."""
    if not isinstance(proposal, dict):
        return {'gate_version': GATE_VERSION, 'checks': {'G0_json_object': False},
                'mechanical_pass': False, 'decision': 'FAIL',
                'engineering_qualified': False, 'accepted': False}

    checks = {}
    checks['G0_identity_scope_proposal_only'] = (
        set(proposal) == TOP_KEYS and proposal.get('format') == FORMAT
        and proposal.get('authority') == 'PROPOSAL_ONLY'
        and proposal.get('scope_node_id') == SCOPE)

    blocks = proposal.get('blocks')
    block_ids = {b['id'] for b in blocks if isinstance(b, dict) and nonblank(b.get('id'))} if isinstance(blocks, list) else set()
    block_by = {b['id']: b for b in blocks if isinstance(b, dict) and nonblank(b.get('id'))} if isinstance(blocks, list) else {}
    checks['G1_block_identity_and_seed_scope'] = (
        unique_ids(blocks) and SEED_BLOCKS <= block_ids and len(block_ids) <= 5
        and all(b.get('kind') == 'BLOCK' and b['id'].startswith('BLOCK:')
                and nonblank(b.get('purpose')) and nonblank_list(b.get('owns'))
                and nonblank_list(b.get('excludes')) for b in (blocks or []) if isinstance(b, dict)))

    allocation = proposal.get('requirement_allocation')
    allocation_ok = isinstance(allocation, list) and len(allocation) == len(REQS)
    owner_map = {}
    if isinstance(allocation, list):
        for item in allocation:
            if (not isinstance(item, dict) or set(item) != {'requirement_id', 'owner_id'}
                    or item.get('requirement_id') not in REQS
                    or item.get('owner_id') not in block_ids | {'CU:UART'}
                    or item['requirement_id'] in owner_map):
                allocation_ok = False
                continue
            owner_map[item['requirement_id']] = item['owner_id']
    allocation_ok &= set(owner_map) == REQS
    block_contracts_ok = checks['G1_block_identity_and_seed_scope']
    traced_interfaces, traced_constraints = set(), set()
    for block in block_by.values():
        br, bi, bc = (block.get(k) for k in ('requirement_refs', 'interface_refs', 'constraint_refs'))
        if (not isinstance(br, list) or len(br) != len(set(x for x in br if isinstance(x, str)))
                or any(x not in REQS or owner_map.get(x) != block['id'] for x in br)
                or not isinstance(bi, list) or any(x not in IFS for x in bi)
                or not isinstance(bc, list) or any(x not in CONS for x in bc)):
            block_contracts_ok = False
        if isinstance(bi, list):
            traced_interfaces.update(x for x in bi if isinstance(x, str))
        if isinstance(bc, list):
            traced_constraints.update(x for x in bc if isinstance(x, str))
        for req_id, owner_id in owner_map.items():
            if owner_id == block['id'] and (not isinstance(br, list) or req_id not in br):
                block_contracts_ok = False
    checks['G1_requirement_allocation_unique_and_consistent'] = allocation_ok and block_contracts_ok
    checks['G1_sds_interface_constraint_coverage'] = traced_interfaces == IFS and traced_constraints == CONS

    rule_sets = {}
    signal_sets = {}
    contract_ok = bool(block_ids) and checks['G1_block_identity_and_seed_scope']
    verification_ok = contract_ok
    for bid, b in block_by.items():
        ins, outs = b.get('inputs'), b.get('outputs')
        if not (isinstance(ins, list) and isinstance(outs, list) and ins and outs):
            contract_ok = False
            ins, outs = [], []
        for signal in ins + outs:
            if not (isinstance(signal, dict) and all(nonblank(signal.get(k))
                    for k in ('name', 'width', 'timing', 'semantics'))):
                contract_ok = False
        signal_sets[bid] = {
            'in': {s['name']: s for s in ins if isinstance(s, dict) and nonblank(s.get('name'))},
            'out': {s['name']: s for s in outs if isinstance(s, dict) and nonblank(s.get('name'))},
        }
        rules, tests = b.get('behavioral_rules'), b.get('verification_obligations')
        if not (unique_ids(rules) and rules and all(nonblank(r.get('when')) and nonblank(r.get('guarantee')) for r in rules)):
            contract_ok = False
        ids = {r['id'] for r in rules if isinstance(r, dict) and nonblank(r.get('id'))} if isinstance(rules, list) else set()
        rule_sets[bid] = ids
        if not (unique_ids(tests) and tests and all(nonblank(t.get('stimulus'))
                and nonblank(t.get('expected')) and t.get('rule_id') in ids for t in tests)
                and {t['rule_id'] for t in tests} == ids):
            verification_ok = False
    checks['G2_explicit_independently_bounded_block_contracts'] = contract_ok
    checks['G4_per_block_local_verification'] = verification_ok
    checks['G4_serializer_failure_modes_explicitly_covered'] = (
        SERIALIZER_RULES <= rule_sets.get('BLOCK:TX_SERIALIZER', set())
        and verification_ok)

    connections = proposal.get('connections')
    conn_ok = unique_ids(connections) and bool(connections)
    conn_by = {c['id']: c for c in connections if isinstance(c, dict) and nonblank(c.get('id'))} if isinstance(connections, list) else {}
    if isinstance(connections, list):
        for conn in connections:
            if not isinstance(conn, dict):
                conn_ok = False
                continue
            producer, consumer = conn.get('producer_block'), conn.get('consumer_block')
            pout = signal_sets.get(producer, {}).get('out', {}).get(conn.get('producer_port'))
            cin = signal_sets.get(consumer, {}).get('in', {}).get(conn.get('consumer_port'))
            if (producer not in block_ids or consumer not in block_ids or producer == consumer
                    or not pout or not cin
                    or not all(nonblank(conn.get(k)) for k in ('width', 'timing', 'protocol'))
                    or pout['width'] != cin['width'] or pout['width'] != conn['width']
                    or pout['timing'] != cin['timing'] or pout['timing'] != conn['timing']):
                conn_ok = False
    agreement = proposal.get('interface_agreements')
    agree_ok = unique_ids(agreement, field='connection_id') and bool(agreement)
    if isinstance(agreement, list):
        agree_ok &= ({a['connection_id'] for a in agreement if isinstance(a, dict) and nonblank(a.get('connection_id'))}
                     == set(conn_by))
        for row in agreement:
            if not isinstance(row, dict) or row.get('status') != 'AGREED' or not nonblank(row.get('justification')):
                agree_ok = False
    checks['G3_all_link_endpoints_agree'] = conn_ok and agree_ok

    composition = proposal.get('composition_obligations')
    comp_ids = {o['id'] for o in composition if isinstance(o, dict) and nonblank(o.get('id'))} if isinstance(composition, list) else set()
    checks['G5_cross_block_obligations'] = (
        unique_ids(composition) and COMPOSITION_RULES <= comp_ids
        and all(o.get('concern') in {'data', 'control', 'clock_reset'}
                and nonblank(o.get('rule')) and nonblank(o.get('verification'))
                for o in (composition or []) if isinstance(o, dict))
        and {o.get('concern') for o in (composition or []) if isinstance(o, dict)}
            == {'data', 'control', 'clock_reset'})

    assumptions, questions = proposal.get('assumptions'), proposal.get('open_questions')
    statuses_ok = isinstance(assumptions, list) and isinstance(questions, list)
    blocking = []
    if statuses_ok:
        statuses_ok = unique_ids(assumptions) and unique_ids(questions)
        for item in assumptions:
            if (not isinstance(item, dict) or item.get('status') not in {'ASSUMED', 'UNRESOLVED'}
                    or not nonblank(item.get('statement'))
                    or type(item.get('blocks_acceptance')) is not bool
                    or item.get('used_as_contract_fact') is not False):
                statuses_ok = False
            if isinstance(item, dict) and item.get('blocks_acceptance') is True:
                blocking.append(item.get('id'))
        for item in questions:
            if (not isinstance(item, dict) or not nonblank(item.get('question'))
                    or type(item.get('blocks_acceptance')) is not bool):
                statuses_ok = False
            if isinstance(item, dict) and item.get('blocks_acceptance') is True:
                blocking.append(item.get('id'))
    checks['G6_unknowns_visible_not_silent_facts'] = statuses_ok
    checks['G6_no_blocking_unresolved_assumptions'] = not blocking
    checks['G6_not_implementation_or_execution'] = (
        not any(k in proposal for k in ('fsm', 'rtl', 'frame_vectors', 'ip_binding',
                                        'implementation_authorized', 'approved')))

    passed = all(checks.values())
    return {
        'gate_version': GATE_VERSION,
        'checks': checks,
        'failed_checks': [name for name, ok in checks.items() if not ok],
        'blocking_unknown_ids': blocking,
        'mechanical_pass': passed,
        'decision': 'PENDING_INDEPENDENT_REVIEW' if passed else 'REVISE_BLOCKED',
        'accepted': False,
        'engineering_qualified': False,
        'independent_behavior_verification_performed': False,
        'reference_rtl_compared': False,
        'production_authorized': False,
        'note': ('Gate checks JSON structure, allocation, signals, declared rules and '
                 'coverage only. It cannot establish semantic correctness, completeness '
                 'of ownership, handshake fidelity, or engineering acceptance. '
                 'Only an independent human review can ACCEPT a contract for Task 2.'),
    }


def synthetic_positive() -> dict:
    """Self-test fixture only: validates checker behavior, not a design."""
    def sig(name, width):
        return {'name': name, 'width': width, 'timing': 'sys_clk', 'semantics': 'defined stimulus or observable'}
    def build_block(bid, reqs, interfaces, constraints, ins, outs, rules):
        return {
            'id': bid, 'kind': 'BLOCK', 'purpose': 'Bounded synthetic contract',
            'owns': ['local function'], 'excludes': ['external clock generation'],
            'requirement_refs': reqs, 'interface_refs': interfaces, 'constraint_refs': constraints,
            'inputs': ins, 'outputs': outs,
            'behavioral_rules': [{'id': rid, 'when': 'specified input event',
                                  'guarantee': 'observable output consequence'} for rid in rules],
            'verification_obligations': [{'id': 'V:' + rid, 'rule_id': rid,
                                          'stimulus': 'drive relevant input',
                                          'expected': 'observe corresponding output'} for rid in rules],
        }
    fifo = build_block('BLOCK:TX_FIFO', ['REQ:TX_FIFO'], ['IF:TX_WRITES'], ['CON:TX_FIFO_DEPTH'],
                       [sig('wdata', '8')], [sig('fifo_byte', '8')], ['FIFO_ORDER'])
    ser = build_block('BLOCK:TX_SERIALIZER', sorted(REQS - {'REQ:TX_FIFO'}),
                      sorted(IFS - {'IF:TX_WRITES'}), ['CON:TX_BIT_TIMING'],
                      [sig('fifo_byte', '8')], [sig('tx_pin', '1')], sorted(SERIALIZER_RULES))
    return {
        'format': FORMAT, 'authority': 'PROPOSAL_ONLY', 'scope_node_id': SCOPE,
        'blocks': [fifo, ser],
        'requirement_allocation': [{'requirement_id': rid,
                                    'owner_id': 'BLOCK:TX_FIFO' if rid == 'REQ:TX_FIFO' else 'BLOCK:TX_SERIALIZER'}
                                   for rid in sorted(REQS)],
        'connections': [{'id': 'LINK:FIFO_SER', 'producer_block': 'BLOCK:TX_FIFO',
                         'producer_port': 'fifo_byte', 'consumer_block': 'BLOCK:TX_SERIALIZER',
                         'consumer_port': 'fifo_byte', 'width': '8', 'timing': 'sys_clk',
                         'protocol': 'queued_byte_handoff'}],
        'interface_agreements': [{'connection_id': 'LINK:FIFO_SER', 'status': 'AGREED',
                                  'justification': 'Matching width and timing; protocol pending semantic review'}],
        'composition_obligations': [{'id': oid, 'concern': ('clock_reset' if oid == 'COMP_BAUD_BOUNDARY'
                                  else 'data' if oid in {'COMP_FIFO_TRANSFER', 'COMP_TX_EMPTY_VS_DONE'} else 'control'),
                                     'rule': 'composable externally observable rule',
                                     'verification': 'directed cross-block stimulus and response'}
                                    for oid in sorted(COMPOSITION_RULES)],
        'assumptions': [], 'open_questions': [],
    }


def self_test() -> int:
    good = synthetic_positive()
    cases = []
    def require(example: dict, check: str):
        report = gate(example)
        if report['checks'].get(check) is not False or report['decision'] != 'REVISE_BLOCKED':
            raise AssertionError('CHECKER_FALSE_NEGATIVE:' + check)
        cases.append(check)
    if not gate(good)['mechanical_pass'] or gate(good)['accepted']:
        raise AssertionError('POSITIVE_CONTROL_OR_AUTO_ACCEPTANCE_FAILED')
    wrong = copy.deepcopy(good); wrong['requirement_allocation'].pop()
    require(wrong, 'G1_requirement_allocation_unique_and_consistent')
    wrong = copy.deepcopy(good); wrong['blocks'][0]['interface_refs'] = []
    require(wrong, 'G1_sds_interface_constraint_coverage')
    wrong = copy.deepcopy(good); wrong['blocks'][0]['behavioral_rules'] = []
    require(wrong, 'G2_explicit_independently_bounded_block_contracts')
    wrong = copy.deepcopy(good); wrong['connections'][0]['width'] = '16'
    require(wrong, 'G3_all_link_endpoints_agree')
    wrong = copy.deepcopy(good); wrong['interface_agreements'] = []
    require(wrong, 'G3_all_link_endpoints_agree')
    wrong = copy.deepcopy(good); wrong['blocks'][1]['verification_obligations'].pop()
    require(wrong, 'G4_per_block_local_verification')
    wrong = copy.deepcopy(good); wrong['blocks'][1]['behavioral_rules'] = [x for x in wrong['blocks'][1]['behavioral_rules'] if x['id'] != 'SER_PARITY_DISABLED']
    wrong['blocks'][1]['verification_obligations'] = [x for x in wrong['blocks'][1]['verification_obligations'] if x['rule_id'] != 'SER_PARITY_DISABLED']
    require(wrong, 'G4_serializer_failure_modes_explicitly_covered')
    wrong = copy.deepcopy(good); wrong['composition_obligations'].pop()
    require(wrong, 'G5_cross_block_obligations')
    wrong = copy.deepcopy(good); wrong['assumptions'] = [{'id': 'ASM:RESET', 'status': 'UNRESOLVED',
        'statement': 'reset polarity not specified', 'blocks_acceptance': True, 'used_as_contract_fact': False}]
    require(wrong, 'G6_no_blocking_unresolved_assumptions')
    wrong = copy.deepcopy(good); wrong['assumptions'] = [{'id': 'ASM:RESET', 'status': 'UNRESOLVED',
        'statement': 'reset polarity not specified', 'blocks_acceptance': False, 'used_as_contract_fact': True}]
    require(wrong, 'G6_unknowns_visible_not_silent_facts')
    wrong = copy.deepcopy(good); wrong['fsm'] = {'states': []}
    require(wrong, 'G0_identity_scope_proposal_only')
    print(f'{GATE_VERSION} offline adversarial self-tests: {len(cases)} PASS')
    return 0


def run() -> int:
    if DEST.exists():
        print('BLOCKED: Task 1 evidence directory already exists; no overwrite or silent retry:', DEST)
        return 2
    if os.environ.get('SILICANA_NVIDIA_RESEARCH_ENABLED') != '1':
        print('BLOCKED: Set SILICANA_NVIDIA_RESEARCH_ENABLED=1 to opt in to one public-source call.')
        return 2
    key = os.environ.get('NVIDIA_API_KEY', '')
    if not key.startswith('nvapi-') or any(c.isspace() for c in key):
        print('BLOCKED: NVIDIA_API_KEY not present or malformed; key is never printed.')
        return 2
    v1 = load_fixed_v1()
    sds_blob = v1.SDS_FILE.read_bytes()
    if sha(sds_blob) != EXPECTED_PUBLIC_SDS_SHA256:
        print('BLOCKED: UART SDS has changed from the fixed public trial; no data sent.')
        return 2
    sds = json.loads(sds_blob)
    pre = v1.preflight(sds)
    if not pre['research_only_preflight_pass']:
        print('BLOCKED: SDS research preflight failed; no data sent.')
        return 2
    packet = v1.project_model_packet(sds)
    prompt = prompt_for(packet)
    baseline = {str(p.relative_to(RESULTS)): sha(p.read_bytes()) for p in RESULTS.rglob('*') if p.is_file()}
    DEST.mkdir()  # Intentional fail-if-exists. Prior trial outputs are read-only.
    save_json(DEST / 'preflight.json', pre)
    save_json(DEST / 'sds_projection.json', packet)
    save_json(DEST / 'request_receipt.json', {
        'gate_version': GATE_VERSION,
        'model': v1.MODEL,
        'sds_sha256': sha(sds_blob),
        'projected_packet_sha256': v1.canonical_hash(packet),
        'prompt_sha256': sha(prompt.encode()),
        'previous_results_sha256': baseline,
        'previous_results_integrity': 'PRE_RUN_DIGEST_MANIFEST_ONLY',
        'model_calls_maximum': 1,
        'model_calls_retries': 0,
        'canonical_sds_updated': False,
        'reference_rtl_in_model_context': False,
        'scope': SCOPE,
        'authority': 'PROPOSAL_ONLY',
    })
    try:
        status, response = v1.run_api(prompt)  # EXACTLY ONE call, never retry.
        choices = response['choices']
        raw = choices[0]['message']['content']
        if not isinstance(raw, str) or not raw.strip() or len(raw) > 100000:
            raise ValueError('EMPTY_OR_OVERSIZED_MODEL_RESPONSE')
        save_json(DEST / 'model_response.json', {
            'http_status': status, 'raw_model_output': raw,
            'output_sha256': sha(raw.encode()),
        })
        # Do NOT silently repair JSON; revision 2's invalid JSON was meaningful.
        proposal = json.loads(raw)
        save_json(DEST / 'draft_block_contracts_unreviewed.json', proposal)
        report = gate(proposal)
        save_json(DEST / 'contract_gate_report.json', report)
        print('NVIDIA HTTP status:', status)
        print('Task 1 mechanical preflight:', 'PASS' if report['mechanical_pass'] else 'FAIL')
        print('Decision:', report['decision'])
        print('Failed checks:', ', '.join(report['failed_checks']) or 'none')
        print('Engineering acceptance: NOT PERFORMED')
        print('Evidence:', DEST)
        return 0 if report['mechanical_pass'] else 3
    except (urllib.error.HTTPError, urllib.error.URLError, ValueError, KeyError,
            IndexError, AttributeError, RuntimeError, TypeError, TimeoutError) as error:
        http = error.code if isinstance(error, urllib.error.HTTPError) else None
        save_json(DEST / 'contract_gate_report.json', {
            'gate_version': GATE_VERSION, 'decision': 'FAIL',
            'failure_type': type(error).__name__, 'http_status': http,
            'accepted': False, 'engineering_qualified': False,
            'model_response_preserved_if_received': (DEST / 'model_response.json').exists(),
            'note': 'No retries or JSON repair. No production authority or engineering acceptance.',
        })
        print('Task 1 failed/inconclusive:', type(error).__name__)
        print('Evidence:', DEST)
        return 4


def main() -> int:
    parser = argparse.ArgumentParser(description=GATE_VERSION)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument('--self-test', action='store_true', help='Offline adversarial checks, no model call')
    modes.add_argument('--run', action='store_true', help='One opt-in NVIDIA request with fixed public SDS')
    args = parser.parse_args()
    self_test()
    if args.self_test:
        return 0
    return run()


if __name__ == '__main__':
    raise SystemExit(main())
