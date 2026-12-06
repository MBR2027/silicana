"""Bounded progressive research transactions. No design approval and no SDS mutation.

Two stages: ingress buffering -> dependent CSR/status interaction. This module
validates *provenance and workflow*, not hardware functional correctness.
"""
from __future__ import annotations
import hashlib
import json
from typing import Any

STAGES = ('BUFFERING', 'CSR_STATUS')
REQUIRED_SCOPE = {'SUBSYS:INGRESS', 'SUBSYS:MGMT'}


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def bounded_text(value: Any, name: str, max_len: int = 4000) -> str:
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= max_len:
        raise ValueError(f'INVALID_{name.upper()}')
    return value.strip()


def validate_stage1(candidate: dict, contract: dict) -> dict:
    """Constrain evidence shape, pins, fixed contracts and review authority.

    Architectures remain unqualified even when this returns successfully.
    """
    if not isinstance(candidate, dict) or set(candidate) != {
        'architecture', 'fifo_depth_beats', 'bypass', 'minimum_output_latency_cycles',
        'ordering', 'rationale', 'assumptions', 'alternatives', 'evidence_plan',
    }:
        raise ValueError('STAGE1_FIELDS_INVALID')
    arch = bounded_text(candidate['architecture'], 'architecture', 120)
    if type(candidate['fifo_depth_beats']) is not int or candidate['fifo_depth_beats'] != contract['fifo']['depth_beats']:
        raise ValueError('FIFO_DEPTH_CONFLICT')
    if type(candidate['bypass']) is not bool or candidate['bypass'] != contract['fifo']['bypass']:
        raise ValueError('FIFO_BYPASS_CONFLICT')
    if type(candidate['minimum_output_latency_cycles']) is not int or candidate['minimum_output_latency_cycles'] < contract['fifo']['minimum_output_latency_cycles']:
        raise ValueError('LATENCY_CONFLICT')
    if candidate['ordering'] != contract['fifo']['ordering']:
        raise ValueError('ORDERING_CONFLICT')
    bounded_text(candidate['rationale'], 'rationale')
    for key in ('assumptions', 'alternatives', 'evidence_plan'):
        values = candidate[key]
        if not isinstance(values, list) or not values or len(values) > 12:
            raise ValueError(f'{key.upper()}_INVALID')
        for item in values: bounded_text(item, key, 500)
    return {'stage': STAGES[0], 'status': 'UNREVIEWED_RESEARCH_CANDIDATE',
            'architecture': arch, 'candidate': candidate, 'candidate_sha256': canonical_hash(candidate),
            'independent_semantic_qa': 'NOT_PERFORMED'}


def validate_stage2(candidate: dict, stage1: dict, contract: dict) -> dict:
    if not isinstance(candidate, dict) or set(candidate) != {
        'upstream_candidate_sha256', 'status_occupancy_source', 'rx_beats_event',
        'tx_packets_event', 'reset_behavior', 'interaction_rationale',
        'dependencies', 'conflicts', 'requalification_plan', 'evidence_plan',
    }:
        raise ValueError('STAGE2_FIELDS_INVALID')
    if candidate['upstream_candidate_sha256'] != stage1['candidate_sha256']:
        raise ValueError('UPSTREAM_DEPENDENCY_STALE')
    if candidate['status_occupancy_source'] != 'fifo_occupancy_pre_edge':
        raise ValueError('CSR_OCCUPANCY_CONFLICT')
    if candidate['rx_beats_event'] != 's_valid_and_s_ready':
        raise ValueError('RX_COUNTER_EVENT_CONFLICT')
    if candidate['tx_packets_event'] != 'm_valid_and_m_ready_and_m_last':
        raise ValueError('TX_COUNTER_EVENT_CONFLICT')
    if candidate['reset_behavior'] != 'sync_active_low_clear':
        raise ValueError('RESET_CONFLICT')
    bounded_text(candidate['interaction_rationale'], 'interaction_rationale')
    for key in ('dependencies', 'conflicts', 'requalification_plan', 'evidence_plan'):
        values = candidate[key]
        if not isinstance(values, list) or len(values) > 12 or (key != 'conflicts' and not values):
            raise ValueError(f'{key.upper()}_INVALID')
        for item in values: bounded_text(item, key, 500)
    # Represent downstream dependency explicitly, even when no conflict is reported.
    if 'FIFO_OCCUPANCY' not in candidate['dependencies'] or 'FIFO_RESET' not in candidate['dependencies']:
        raise ValueError('CROSS_SCOPE_DEPENDENCY_MISSING')
    return {'stage': STAGES[1], 'status': 'UNREVIEWED_RESEARCH_CANDIDATE',
            'candidate': candidate, 'candidate_sha256': canonical_hash(candidate),
            'upstream_candidate_sha256': stage1['candidate_sha256'],
            'independent_semantic_qa': 'NOT_PERFORMED'}


def stage_prompt(stage: str, contract: dict, upstream: dict | None = None) -> dict:
    """Model-independent prompt packet; no paid or implicit inference call."""
    context = {'contract_digest': contract['digest'],
               'normative': {key: contract[key] for key in ('fifo', 'clock_reset', 'stream_rules', 'csr')},
               'authority': 'NO_AUTHORITY_GRANTED',
               'constraints': ['Do not alter normative product contracts.',
                               'Raise a CONTRACT_DEFECT when inputs conflict.',
                               'Output JSON only with requested keys.',
                               'Do not claim verification, RTL, or authorization.']}
    if stage == 'BUFFERING':
        context['task'] = 'Propose a bounded ingress FIFO microarchitecture with alternatives and an evidence plan.'
        context['json_fields'] = ['architecture','fifo_depth_beats','bypass','minimum_output_latency_cycles','ordering',
                                  'rationale','assumptions','alternatives','evidence_plan']
    elif stage == 'CSR_STATUS' and upstream:
        context['task'] = 'Elaborate CSR/status interactions using the pinned buffering decision; reconcile dependencies.'
        context['upstream_stage1'] = upstream
        context['json_fields'] = ['upstream_candidate_sha256','status_occupancy_source','rx_beats_event',
                                  'tx_packets_event','reset_behavior','interaction_rationale','dependencies',
                                  'conflicts','requalification_plan','evidence_plan']
    else: raise ValueError('UNSUPPORTED_STAGE_OR_UPSTREAM')
    return context
