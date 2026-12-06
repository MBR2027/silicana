#!/usr/bin/env python3
"""SILICANA UART TX directed rework v2. Opt-in public-source research only.

One additional NVIDIA request. Never mutates canonical SDS, v1 evidence,
Governor state, or production artifacts. No model-generated code is executed.
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import sys
import urllib.error


ROOT = Path(__file__).resolve().parent
TRIAL = ROOT / 'research' / 'uart_tx_trial'
V1 = TRIAL / 'results'
V2 = V1 / 'revision_2'
REQUIREMENTS = {'REQ:TX_FRAME', 'REQ:TX_PARITY', 'REQ:TX_FIFO',
                'REQ:TX_DISABLE', 'REQ:TX_DONE', 'REQ:TX_STATUS'}
INTERFACES = {'IF:TX_WRITES', 'IF:TX_CONFIG', 'IF:BAUD', 'IF:TX_PIN', 'IF:TX_EVENTS'}
CONSTRAINTS = {'CON:TX_BIT_TIMING', 'CON:TX_FIFO_DEPTH'}
EXPECTED_ROLES = {'idle', 'start', 'data', 'parity', 'stop', 'disabled'}
REQUIRED_V1_FILES = (
    'preflight.json', 'work_packet.json', 'request_receipt.json',
    'model_response.json', 'microarch_proposal_unreviewed.json',
    'independent_verification_report.json',
)


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def load_v1_module():
    file = TRIAL / 'run_uart_tx.py'
    if not file.is_file():
        raise RuntimeError('UART_V1_TRIAL_MISSING')
    spec = importlib.util.spec_from_file_location('uart_tx_v1_source_pinned', file)
    if spec is None or spec.loader is None:
        raise RuntimeError('CANNOT_LOAD_RESEARCH_V1_MODULE')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def load_v1_evidence():
    missing = [name for name in REQUIRED_V1_FILES if not (V1 / name).is_file()]
    if missing:
        raise RuntimeError('V1_EVIDENCE_MISSING: ' + ', '.join(missing))
    report = json.loads((V1 / 'independent_verification_report.json').read_text())
    if (report.get('mechanical_pass') is not False or
            report.get('checks', {}).get('golden_frame_vectors_match') is not False):
        raise RuntimeError('V1_IS_NOT_THE_EXPECTED_FAILED_GENERATION')
    proposal = json.loads((V1 / 'microarch_proposal_unreviewed.json').read_text())
    return report, proposal


REWORK = {
    'directive_id': 'RWK-UART-TX-REV1-001',
    'target_scope_node_id': 'EU:UART_TX',
    'revision_1_disposition': 'NO_GO_UNREVIEWED',
    'authority': 'RESEARCH_ONLY_NO_WRITEBACK',
    'observed_defects': [
        {'id': 'TX-RWK-01', 'severity': 'FUNCTIONAL',
         'finding': 'No S_DATA to S_STOP transition when parity is disabled',
         'required_resolution': 'Provide an explicit parity-disabled data-to-stop FSM path and verification obligation'},
        {'id': 'TX-RWK-02', 'severity': 'FUNCTIONAL',
         'finding': 'S_DISABLED has no exit on TX re-enable',
         'required_resolution': 'Provide an explicit disabled-to-active FSM path and prove queued bytes can resume'},
        {'id': 'TX-RWK-03', 'severity': 'BEHAVIORAL',
         'finding': 'All five declarative frame vectors disagree with independent UART framing oracle',
         'required_resolution': 'Correct all five bit strings for start/8 LSB data/optional parity/stop'},
        {'id': 'TX-RWK-04', 'severity': 'SPECIFICATION',
         'finding': 'Bit-counter update and exit boundaries are not precise enough to rule out off-by-one error',
         'required_resolution': 'State initialization, tick-driven increment, and exact eight-bit termination'},
        {'id': 'TX-RWK-05', 'severity': 'DECOMPOSITION',
         'finding': 'Constraints were incorrectly listed as design blocks, and per-block contracts were missing',
         'required_resolution': 'Separate real blocks from constraints; define implementable contracts per block'},
        {'id': 'TX-RWK-06', 'severity': 'QUALIFICATION_GAP',
         'finding': 'tx_done timing relative to stop completion and FIFO empty was underspecified',
         'required_resolution': 'Specify completion boundary and local/cross-block verification checks'},
    ],
}


def valid_nonblank(value):
    return isinstance(value, str) and bool(value.strip())


def valid_signal(value):
    return (isinstance(value, dict) and valid_nonblank(value.get('name'))
            and valid_nonblank(value.get('width'))
            and valid_nonblank(value.get('semantics')))


def list_of_nonblank(value):
    return isinstance(value, list) and bool(value) and all(valid_nonblank(x) for x in value)


def assessment(proposal, v1mod):
    """Falsifiable structural, local-contract and frame-oracle checks only.

    This is NOT independent simulation, formal verification, or actual RTL
    conformance. It deliberately rejects known v1 holes but cannot prove
    arbitrary FSM guard semantics or integration correctness.
    """
    checks = {}
    if not isinstance(proposal, dict):
        return {'checks': {'json_object': False}, 'mechanical_pass': False,
                'engineering_qualified': False, 'independent_rtl_verified': False}

    checks['identity_and_authority'] = (
        proposal.get('format') == 'silicana-uart-tx-rework-v0.1'
        and proposal.get('authority') == 'PROPOSAL_ONLY'
        and proposal.get('scope_node_id') == 'EU:UART_TX')

    blocks = proposal.get('design_blocks')
    block_ids = set()
    checks['real_blocks_not_constraints'] = isinstance(blocks, list) and len(blocks) >= 3
    if isinstance(blocks, list):
        for b in blocks:
            if not (isinstance(b, dict) and b.get('kind') == 'BLOCK'
                    and valid_nonblank(b.get('id'))
                    and valid_nonblank(b.get('purpose'))
                    and list_of_nonblank(b.get('owns'))):
                checks['real_blocks_not_constraints'] = False
                continue
            if b['id'].startswith('CON:') or b['id'] in block_ids:
                checks['real_blocks_not_constraints'] = False
            block_ids.add(b['id'])
        if len(block_ids) != len(blocks):
            checks['real_blocks_not_constraints'] = False

    contracts = proposal.get('block_contracts')
    contract_ids = set()
    contracts_for = set()
    req_coverage, iface_coverage, constraint_coverage = set(), set(), set()
    contracts_valid = isinstance(contracts, list) and len(contracts) == len(block_ids)
    if isinstance(contracts, list):
        for c in contracts:
            if not isinstance(c, dict):
                contracts_valid = False
                continue
            cid, bid = c.get('id'), c.get('block_id')
            if (not valid_nonblank(cid) or cid in contract_ids
                    or not valid_nonblank(bid) or bid not in block_ids or bid in contracts_for):
                contracts_valid = False
            if valid_nonblank(cid):
                contract_ids.add(cid)
            if isinstance(bid, str):
                contracts_for.add(bid)
            for attr, expected, coverage in (
                    ('requirement_refs', REQUIREMENTS, req_coverage),
                    ('interface_refs', INTERFACES, iface_coverage),
                    ('constraint_refs', CONSTRAINTS, constraint_coverage)):
                refs = c.get(attr)
                if not isinstance(refs, list) or any(not isinstance(x, str) or x not in expected for x in refs):
                    contracts_valid = False
                else:
                    coverage.update(refs)
            if (not isinstance(c.get('inputs'), list)
                    or not isinstance(c.get('outputs'), list)
                    or not c.get('inputs') or not c.get('outputs')
                    or not all(valid_signal(v) for v in c['inputs'] + c['outputs'])):
                contracts_valid = False
            rules = c.get('behavioral_rules')
            if (not isinstance(rules, list) or not rules
                    or not all(isinstance(r, dict) and valid_nonblank(r.get('id'))
                               and valid_nonblank(r.get('when')) and valid_nonblank(r.get('guarantee'))
                               for r in rules)):
                contracts_valid = False
            obligations = c.get('verification_obligations')
            if (not isinstance(obligations, list) or not obligations
                    or not all(isinstance(v, dict) and valid_nonblank(v.get('id'))
                               and valid_nonblank(v.get('test')) and valid_nonblank(v.get('pass_condition'))
                               for v in obligations)):
                contracts_valid = False
    checks['per_block_contracts_nonvacuous'] = contracts_valid and contracts_for == block_ids
    checks['sds_requirements_covered_by_contracts'] = req_coverage == REQUIREMENTS
    checks['sds_interfaces_covered_by_contracts'] = iface_coverage == INTERFACES
    checks['sds_constraints_covered_by_contracts'] = constraint_coverage == CONSTRAINTS

    connections = proposal.get('connections')
    checks['block_interconnect_declared'] = isinstance(connections, list) and len(connections) >= 2
    undirected = {bid:set() for bid in block_ids}
    if isinstance(connections, list):
        for e in connections:
            if not (isinstance(e, dict) and isinstance(e.get('from_block'),str)
                    and isinstance(e.get('to_block'),str)
                    and e.get('from_block') in block_ids
                    and e.get('to_block') in block_ids
                    and e['from_block'] != e['to_block']
                    and valid_nonblank(e.get('signal'))
                    and valid_nonblank(e.get('protocol'))):
                checks['block_interconnect_declared'] = False
            else:
                undirected[e['from_block']].add(e['to_block'])
                undirected[e['to_block']].add(e['from_block'])
    connected = set()
    if block_ids and checks['block_interconnect_declared']:
        pending = [next(iter(block_ids))]
        while pending:
            current = pending.pop()
            if current in connected:
                continue
            connected.add(current)
            pending.extend(undirected[current] - connected)
    checks['all_blocks_connected'] = bool(block_ids) and connected == block_ids

    fsm = proposal.get('fsm')
    fsm = fsm if isinstance(fsm, dict) else {}
    states = fsm.get('states')
    roles = fsm.get('state_roles')
    transitions = fsm.get('transitions')
    state_ids = set()
    state_shape = isinstance(states, list) and len(states) >= 6
    if isinstance(states, list):
        for state in states:
            if not (isinstance(state, dict) and valid_nonblank(state.get('id'))
                    and valid_nonblank(state.get('description'))):
                state_shape = False
            elif state['id'] in state_ids:
                state_shape = False
            else:
                state_ids.add(state['id'])
    checks['fsm_roles_defined'] = (state_shape and isinstance(roles, dict)
         and set(roles) == EXPECTED_ROLES
         and all(isinstance(x,str) for x in roles.values())
         and set(roles.values()) <= state_ids
         and len(set(roles.values())) == len(EXPECTED_ROLES)) if isinstance(roles, dict) else False
    transition_shape = isinstance(transitions, list) and len(transitions) >= 8
    edges = set()
    transition_ids = set()
    if isinstance(transitions, list):
        for t in transitions:
            if not (isinstance(t, dict) and valid_nonblank(t.get('id'))
                    and isinstance(t.get('from'),str) and isinstance(t.get('to'),str)
                    and t.get('from') in state_ids and t.get('to') in state_ids
                    and valid_nonblank(t.get('condition_id'))
                    and valid_nonblank(t.get('guard')) and valid_nonblank(t.get('action'))):
                transition_shape = False
                continue
            if t['id'] in transition_ids:
                transition_shape = False
            transition_ids.add(t['id'])
            edges.add((t['from'], t['to'], t['condition_id']))
    checks['fsm_transitions_well_formed'] = transition_shape

    def required_transition(src_role, dst_role, condition):
        return (checks['fsm_roles_defined'] and transition_shape
                and (roles[src_role], roles[dst_role], condition) in edges)

    checks['parity_disabled_data_to_stop'] = required_transition('data','stop','PARITY_DISABLED')
    checks['parity_enabled_data_to_parity'] = required_transition('data','parity','PARITY_ENABLED')
    checks['disabled_state_exit_on_enable'] = required_transition('disabled','idle','TX_REENABLED')
    checks['stop_completion_explicit'] = required_transition('stop','idle','STOP_COMPLETED')
    checks['idle_to_disabled_explicit'] = required_transition('idle','disabled','TX_DISABLED')

    bitcounter = fsm.get('bit_counter_contract')
    checks['eight_data_bits_counter_bounds'] = (isinstance(bitcounter,dict)
        and type(bitcounter.get('bits_per_frame')) is int and bitcounter['bits_per_frame'] == 8
        and type(bitcounter.get('first_bit_index')) is int and bitcounter['first_bit_index'] == 0
        and type(bitcounter.get('last_bit_index')) is int and bitcounter['last_bit_index'] == 7
        and bitcounter.get('advances_on') == 'BAUD_TICK'
        and bitcounter.get('exit_after_final_bit') is True)
    completion = fsm.get('tx_done_contract')
    checks['tx_done_after_final_stop_and_fifo_empty'] = (isinstance(completion,dict)
        and completion.get('trigger') == 'FINAL_STOP_BIT_COMPLETED'
        and completion.get('fifo_empty_required') is True
        and completion.get('distinct_from_tx_empty') is True)

    # Structural reachability only; conditions themselves still need independent verification.
    reachable = set()
    if checks['fsm_roles_defined'] and transition_shape:
        reachable = {roles['idle']}
        pending = [roles['idle']]
        while pending:
            src = pending.pop()
            for a,b,_ in edges:
                if a == src and b not in reachable:
                    reachable.add(b)
                    pending.append(b)
    checks['all_declared_states_reachable'] = bool(reachable) and state_ids == reachable

    vectors = proposal.get('frame_vectors')
    unique = {}
    shapes = isinstance(vectors, list) and len(vectors) == len(v1mod.TEST_VECTORS)
    if isinstance(vectors, list):
        for v in vectors:
            if (not isinstance(v, dict) or type(v.get('byte')) is not int
                    or not isinstance(v.get('parity'), str)
                    or v['parity'] not in ('none', 'odd', 'even')
                    or not isinstance(v.get('bits'), str)
                    or set(v['bits']) - {'0', '1'}):
                shapes = False
                continue
            if (v['byte'], v['parity']) in unique:
                shapes = False
            unique[(v['byte'], v['parity'])] = v['bits']
    checks['all_five_golden_frames'] = (shapes and len(unique) == len(v1mod.TEST_VECTORS)
        and all(unique.get(key) == v1mod.golden_frame(*key) for key in v1mod.TEST_VECTORS))

    trace = proposal.get('requirement_trace')
    mapped = set()
    checks['requirement_trace_valid'] = isinstance(trace, list) and len(trace) == len(REQUIREMENTS)
    if isinstance(trace, list):
        for item in trace:
            if not isinstance(item, dict):
                checks['requirement_trace_valid'] = False
                continue
            rid, bs = item.get('requirement_id'), item.get('implementation_blocks')
            if (not isinstance(rid,str) or rid not in REQUIREMENTS or rid in mapped
                    or not isinstance(bs, list) or not bs
                    or any(not isinstance(x, str) or x not in block_ids for x in bs)
                    or not valid_nonblank(item.get('verification_obligation'))):
                checks['requirement_trace_valid'] = False
            if isinstance(rid, str):
                mapped.add(rid)
    checks['requirement_trace_valid'] &= mapped == REQUIREMENTS

    verification = proposal.get('verification_plan')
    checks['verification_plan_valid'] = (isinstance(verification, list)
        and len(verification) == len(REQUIREMENTS)
        and all(isinstance(x, dict) and isinstance(x.get('requirement_id'),str)
                and x.get('requirement_id') in REQUIREMENTS
                and valid_nonblank(x.get('check')) for x in verification)
        and len({x['requirement_id'] for x in verification}) == len(REQUIREMENTS)) if isinstance(verification, list) else False

    composition = proposal.get('composition_obligations')
    concerns = set()
    checks['cross_block_obligations_defined'] = isinstance(composition, list) and len(composition) >= 3
    if isinstance(composition, list):
        for item in composition:
            if not (isinstance(item, dict) and item.get('concern') in ('data','control','clock_reset')
                    and valid_nonblank(item.get('id'))
                    and valid_nonblank(item.get('rule'))
                    and valid_nonblank(item.get('verification'))):
                checks['cross_block_obligations_defined'] = False
            else:
                concerns.add(item['concern'])
    checks['cross_block_obligations_defined'] &= concerns == {'data','control','clock_reset'}
    checks['assumptions_and_unknowns_recorded'] = (
        isinstance(proposal.get('assumptions'), list)
        and isinstance(proposal.get('open_questions'), list)
        and all(valid_nonblank(x) for name in ('assumptions','open_questions')
                for x in proposal[name]))

    return {
        'checks': checks,
        'failed_checks': [k for k,v in checks.items() if not v],
        'mechanical_pass': all(checks.values()),
        'engineering_qualified': False,
        'independent_rtl_verified': False,
        'generated_design_simulated': False,
        'production_signoff_authorized': False,
        'decision': 'PENDING_INDEPENDENT_ENGINEERING_REVIEW',
        'qualification_limit': ('Structural transitions and bit-vector declarations do not prove actual '
            'FSM guard semantics, RTL functional correctness, FIFO behavior, timing, CDC, '
            'power, security, or system composition. This checker is deliberately narrower '
            'than engineering qualification.'),
    }


def make_prompt(packet):
    return (
        'Research-only directed rework of a failed UART TX microarchitecture. '
        'Use the following SAME bounded canonical SDS projection and the explicit '
        'revision-1 defects; do not use or infer reference RTL. No authority or '
        'approval is granted. Produce a fresh implementable architectural decomposition '
        'and IP-grade contracts for each actual block. Do not treat CONSTRAINT nodes '
        'as design blocks or manufacture an IP_INSTANCE binding. The SDS is read-only. '
        'Return exactly one JSON object, no Markdown. Required top-level fields: '
        'format, authority, scope_node_id, design_blocks, block_contracts, connections, '
        'fsm, frame_vectors, requirement_trace, verification_plan, '
        'composition_obligations, assumptions, open_questions. '
        'Set format=silicana-uart-tx-rework-v0.1, authority=PROPOSAL_ONLY, '
        'scope_node_id=EU:UART_TX. '
        'design_blocks: at least three {id,kind:"BLOCK",purpose,owns:[nonempty strings]}, '
        'real functional blocks only; do not use SDS CON: IDs as blocks. '
        'block_contracts: exactly one per design block with '
        '{id,block_id,requirement_refs,interface_refs,constraint_refs,inputs,outputs,behavioral_rules,verification_obligations}. '
        'Each signal in inputs/outputs is {name,width,semantics}; each behavioral_rules '
        'item is {id,when,guarantee}; each verification_obligations item is '
        '{id,test,pass_condition}. All lists must be substantive. Collectively, '
        'contract references must cover every SDS REQ, IF and CON. '
        'connections: at least two {from_block,to_block,signal,protocol} between blocks. '
        'fsm: {states:[{id,description}], state_roles:{idle,start,data,parity,stop,disabled}, '
        'transitions:[{id,from,to,condition_id,guard,action}], '
        'bit_counter_contract:{bits_per_frame:8,first_bit_index:0,last_bit_index:7,advances_on:"BAUD_TICK",exit_after_final_bit:true}, '
        'tx_done_contract:{trigger:"FINAL_STOP_BIT_COMPLETED",fifo_empty_required:true,distinct_from_tx_empty:true}}. '
        'Roles are exact keys mapped to state IDs; all states must be reachable from idle. '
        'Include explicit transitions from role DATA to STOP with '
        'condition_id=PARITY_DISABLED; DATA to PARITY with PARITY_ENABLED; '
        'DISABLED to IDLE with TX_REENABLED; STOP to IDLE with STOP_COMPLETED; '
        'IDLE to DISABLED with TX_DISABLED. Include start/data/parity tick transitions '
        'and FIFO sequencing. Do not skip any data bits or stop-bit timing. '
        'frame_vectors: exactly five {byte,parity,bits} for '
        '(165,none),(0,odd),(255,even),(53,odd),(127,even); bits is raw 0/1 sequence '
        'START+8 LSB-FIRST DATA+optional parity+STOP. Compute each one carefully. '
        'requirement_trace: for each SDS REQ {requirement_id,implementation_blocks,verification_obligation}; '
        'verification_plan: for each SDS REQ {requirement_id,check}. '
        'composition_obligations: at least one each for data, control, clock_reset '
        '{id,concern,rule,verification}. assumptions and open_questions arrays; never invent '
        'unspecified full-FIFO, mid-frame reconfiguration, or reset polarity behavior. '
        'Be precise about FIFO-empty versus TX-done and the end of stop-bit timing. '
        '\nCANONICAL SDS READ-ONLY PROJECTION:\n' + json.dumps(packet, sort_keys=True)
        + '\nSTRUCTURED DIRECTED REWORK ORDER:\n' + json.dumps(REWORK, sort_keys=True)
    )


def write_json(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')


def offline_selftest(v1mod):
    """Adversarial checks of the stricter validator without an API call."""
    b = ['B:FIFO','B:SERIAL','B:CONTROL']
    blocks = [{'id':x,'kind':'BLOCK','purpose':x + ' responsibilities','owns':['functional behavior']}
              for x in b]
    contracts = []
    for i,x in enumerate(b):
        reqs = sorted(REQUIREMENTS)[i::len(b)]
        ifaces = sorted(INTERFACES)[i::len(b)]
        constraints = sorted(CONSTRAINTS)[i::len(b)]
        contracts.append({'id':'IPC:'+x,'block_id':x,'requirement_refs':reqs,
            'interface_refs':ifaces,'constraint_refs':constraints,
            'inputs':[{'name':'in','width':'1','semantics':'sampled'}],
            'outputs':[{'name':'out','width':'1','semantics':'driven'}],
            'behavioral_rules':[{'id':'BR:'+x,'when':'enabled','guarantee':'defined behavior'}],
            'verification_obligations':[{'id':'V:'+x,'test':'directed test',
                                         'pass_condition':'oracle match'}]})
    roles = {x:x.upper() for x in EXPECTED_ROLES}
    transitions = []
    for n,(a,d,cond) in enumerate([
        ('idle','start','TX_ENABLED_AND_DATA'),
        ('idle','disabled','TX_DISABLED'),
        ('disabled','idle','TX_REENABLED'),
        ('start','data','BAUD_TICK'),
        ('data','data','MORE_DATA_BITS'),
        ('data','parity','PARITY_ENABLED'),
        ('data','stop','PARITY_DISABLED'),
        ('parity','stop','BAUD_TICK'),
        ('stop','idle','STOP_COMPLETED'),
    ]):
        transitions.append({'id':'T'+str(n),'from':roles[a],'to':roles[d],
                            'condition_id':cond,'guard':cond,'action':'advance bit'})
    good = {'format':'silicana-uart-tx-rework-v0.1','authority':'PROPOSAL_ONLY',
        'scope_node_id':'EU:UART_TX','design_blocks':blocks,'block_contracts':contracts,
        'connections':[{'from_block':b[0],'to_block':b[1],'signal':'data','protocol':'ready_valid'},
                       {'from_block':b[2],'to_block':b[1],'signal':'enable','protocol':'level'}],
        'fsm':{'states':[{'id':v,'description':k} for k,v in roles.items()],
               'state_roles':roles,'transitions':transitions,
               'bit_counter_contract':{'bits_per_frame':8,'first_bit_index':0,'last_bit_index':7,
                                       'advances_on':'BAUD_TICK','exit_after_final_bit':True},
               'tx_done_contract':{'trigger':'FINAL_STOP_BIT_COMPLETED',
                                   'fifo_empty_required':True,'distinct_from_tx_empty':True}},
        'frame_vectors':[{'byte':byte,'parity':mode,'bits':v1mod.golden_frame(byte,mode)}
                         for byte,mode in v1mod.TEST_VECTORS],
        'requirement_trace':[{'requirement_id':r,'implementation_blocks':[b[1]],
                              'verification_obligation':'directed verification'} for r in sorted(REQUIREMENTS)],
        'verification_plan':[{'requirement_id':r,'check':'directed test'} for r in sorted(REQUIREMENTS)],
        'composition_obligations':[{'id':'CU:'+c,'concern':c,'rule':'integration invariant',
                                     'verification':'integration test'} for c in ('data','control','clock_reset')],
        'assumptions':[],'open_questions':['reset polarity unresolved']}
    assert assessment(good, v1mod)['mechanical_pass'], assessment(good,v1mod)['failed_checks']
    cases = [
        ('parity_disabled',lambda p:p['fsm']['transitions'].pop(6),'parity_disabled_data_to_stop'),
        ('disabled_exit',lambda p:p['fsm']['transitions'].pop(2),'disabled_state_exit_on_enable'),
        ('bad_frame',lambda p:p['frame_vectors'][0].update(bits='0000000000'),'all_five_golden_frames'),
        ('fake_block',lambda p:p['design_blocks'][0].update(kind='CONSTRAINT'),'real_blocks_not_constraints'),
        ('empty_contract',lambda p:p['block_contracts'][0].update(behavioral_rules=[]),'per_block_contracts_nonvacuous'),
        ('wrong_counter',lambda p:p['fsm']['bit_counter_contract'].update(last_bit_index=8),'eight_data_bits_counter_bounds'),
        ('early_done',lambda p:p['fsm']['tx_done_contract'].update(trigger='FIFO_EMPTY'),'tx_done_after_final_stop_and_fifo_empty'),
        ('isolated_block',lambda p:p['connections'][1].update(from_block=b[0]),'all_blocks_connected'),
    ]
    for label,mutation,expected_failed_check in cases:
        bad = copy.deepcopy(good)
        mutation(bad)
        report = assessment(bad, v1mod)
        assert not report['mechanical_pass'] and not report['checks'][expected_failed_check], label
    return len(cases) + 1


def run(v1mod):
    if V2.exists():
        raise RuntimeError('REVISION_2_ALREADY_EXISTS_REFUSING_OVERWRITE')
    report, proposal = load_v1_evidence()
    sds = v1mod.load_sds()
    pf = v1mod.preflight(sds)
    if not pf['research_only_preflight_pass']:
        raise RuntimeError('CANONICAL_SDS_PREFLIGHT_FAILED')
    packet = v1mod.project_model_packet(sds)
    if not packet.get('reference_rtl_included') is False:
        raise RuntimeError('REFERENCE_RTL_MUST_NOT_BE_SENT')
    if os.environ.get('SILICANA_NVIDIA_RESEARCH_ENABLED') != '1':
        raise RuntimeError('RESEARCH_OPT_IN_REQUIRED_BEFORE_OUTPUT_CREATION')
    api_key = os.environ.get('NVIDIA_API_KEY','')
    if not api_key.startswith('nvapi-') or any(c.isspace() for c in api_key):
        raise RuntimeError('NVIDIA_KEY_MISSING_OR_MALFORMED_BEFORE_OUTPUT_CREATION')
    prompt = make_prompt(packet)
    if ('https://' in prompt or 'uart_tx.sv' in prompt or 'Authorization: Bearer' in prompt):
        raise RuntimeError('UNAPPROVED_CONTEXT_LEAK_IN_PROMPT')

    # Reserve a unique output directory before any paid/external work; preserve
    # a byte-for-byte frozen copy of v1 and a content-addressed manifest.
    V2.mkdir(parents=True, exist_ok=False)
    frozen = V2 / 'revision_1_frozen'
    frozen.mkdir()
    manifest = {}
    for name in REQUIRED_V1_FILES:
        src = V1 / name
        dst = frozen / name
        shutil.copy2(src, dst)
        if sha(src.read_bytes()) != sha(dst.read_bytes()):
            raise RuntimeError('V1_FREEZE_INTEGRITY_MISMATCH')
        manifest[name] = sha(src.read_bytes())
    write_json(V2 / 'revision_1_frozen_manifest.json', {'file_sha256':manifest,
        'revision_1_mechanical_pass':False,'revision_1_disposition':'NO_GO_UNREVIEWED'})
    write_json(V2 / 'directed_rework_order.json', REWORK)
    write_json(V2 / 'work_packet.json',packet)
    write_json(V2 / 'request_receipt.json', {
        'sds_sha256':sha(v1mod.SDS_FILE.read_bytes()),
        'v1_proposal_sha256':manifest['microarch_proposal_unreviewed.json'],
        'packet_sha256':sha(json.dumps(packet,sort_keys=True).encode()),
        'prompt_sha256':sha(prompt.encode()),
        'model':v1mod.MODEL, 'authority':'PROPOSAL_ONLY',
        'rtl_context_included':False, 'schema_modified':False,
        'original_v1_untouched':True})

    try:
        status, response = v1mod.run_api(prompt)  # exactly one request; no retry
        raw = response.get('choices',[{}])[0].get('message',{}).get('content')
        if not isinstance(raw,str) or not raw.strip() or len(raw)>300000:
            raise ValueError('EMPTY_OR_OVERSIZED_REV2_MODEL_OUTPUT')
        write_json(V2/'model_response.json', {'http_status':status,
            'raw_model_output':raw,'response_sha256':sha(raw.encode())})
        normalized = raw.strip()
        if normalized.startswith('```'):
            normalized = normalized.split('\n',1)[1].rsplit('```',1)[0].strip()
        p = json.loads(normalized)
        write_json(V2/'microarch_proposal_unreviewed.json',p)
        outcome = assessment(p,v1mod)
        write_json(V2/'independent_verification_report.json',outcome)
        print('NVIDIA HTTP status:',status)
        print('Revision 2 mechanical pass:',outcome['mechanical_pass'])
        print('Failed checks:',outcome['failed_checks'])
        print('Engineering signoff: NOT PERFORMED')
        print('Evidence directory:',V2)
        return 0 if outcome['mechanical_pass'] else 3
    except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError,
            RuntimeError, ValueError, KeyError, IndexError) as exc:
        code = exc.code if isinstance(exc,urllib.error.HTTPError) else None
        write_json(V2/'independent_verification_report.json',{
            'outcome':'FAIL_OR_INCONCLUSIVE','http_status':code,
            'failure_type':type(exc).__name__,'mechanical_pass':False,
            'engineering_qualified':False,'independent_rtl_verified':False,
            'note':'No automatic retry and no credential data recorded.'})
        print('Revision 2 failed/inconclusive:',type(exc).__name__,
              f'(HTTP {code})' if code else '')
        return 4


def main():
    parser = argparse.ArgumentParser()
    mutually = parser.add_mutually_exclusive_group(required=True)
    mutually.add_argument('--self-test',action='store_true')
    mutually.add_argument('--run',action='store_true')
    args = parser.parse_args()
    v1mod = load_v1_module()
    tests = offline_selftest(v1mod)
    print('Revision 2 checker self-tests passed:',tests)
    if args.self_test:
        print('No model call made; original SDS and revision 1 untouched.')
        return 0
    return run(v1mod)


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except RuntimeError as error:
        print('BLOCKED:',str(error))
        raise SystemExit(2)
