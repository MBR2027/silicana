"""SLC-002: bounded, non-dispatching microarchitecture proposal and SDS decision write-back.

This adapter uses the existing SDS v0.5 typed graph, validator, and digest.
It cannot approve itself or grant product/implementation/dispatch authority.
"""
from __future__ import annotations
import copy
import hashlib
import json
import re
from typing import Any, Dict, List

from engineering import engineering_digest, sha256_hex
from unified_sds import validate

SCOPE = ('SUBSYS:INGRESS', 'SUBSYS:EGRESS', 'SUBSYS:MGMT')
REQUIRED_CHOICES = ('SL-001','SL-002','SL-003','SL-004','SL-005','SL-006','SL-007')
ALLOWED_DECISION_KEYS = ('clocking','stream','packet_rules','routing','fifo','counters','csr_transport')

class ElaborationError(ValueError):
    pass


def canonical_hash(value: Any) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()).hexdigest()


def _assert_parent(parent: Dict[str, Any]):
    if parent.get('schema_version') != 'silicana-sds-v0.5':
        raise ElaborationError('Requires existing SDS v0.5')
    if any(x.get('severity') == 'ERROR' for x in validate(parent)):
        raise ElaborationError('Parent SDS has validation errors')
    if any(parent.get('authorizations', {}).values()):
        raise ElaborationError('Research write-back requires zero parent authorizations')
    if parent.get('maturity') != 'EXPLORATION':
        raise ElaborationError('Research write-back requires EXPLORATION maturity')
    if parent.get('engineering_digest') != engineering_digest(parent):
        raise ElaborationError('Parent engineering identity mismatch')


def validate_proposal(parent: Dict[str, Any], proposal: Dict[str, Any]) -> List[str]:
    errors: List[str] = []
    try:
        _assert_parent(parent)
    except ElaborationError as e:
        return [str(e)]
    pin = proposal.get('parent_pin', {})
    if pin.get('project_id') != parent['project_id'] or pin.get('revision') != parent['revision'] or pin.get('engineering_digest') != parent['engineering_digest']:
        errors.append('PARENT_PIN_MISMATCH')
    if proposal.get('format') != 'silicana-microarch-proposal-v0.1':
        errors.append('FORMAT')
    if proposal.get('authority') != 'PROPOSAL_ONLY':
        errors.append('AUTHORITY_NOT_PROPOSAL_ONLY')
    scope = proposal.get('scope_node_ids')
    by = {n['id']: n for n in parent['nodes']}
    if not isinstance(scope, list) or len(scope) != len(set(scope)) or not scope or any(n not in by for n in scope):
        errors.append('INVALID_SCOPE')
    if not isinstance(scope, list) or set(scope) != set(SCOPE):
        errors.append('SLICE_SCOPE_MISMATCH')
    choices = proposal.get('choices')
    if not isinstance(choices, dict) or set(choices) != set(REQUIRED_CHOICES):
        errors.append('CHOICE_IDS_INCOMPLETE')
        return errors
    if set(proposal.get('decision_details',{})) != set(ALLOWED_DECISION_KEYS):
        errors.append('DETAIL_DOMAINS_INCOMPLETE')
    for key,value in choices.items():
        if not isinstance(value,dict) or not value.get('decision') or not isinstance(value.get('rationale'),str) or not value['rationale'].strip():
            errors.append('INCOMPLETE_CHOICE:'+key)
    details = proposal.get('decision_details',{})
    if not isinstance(details,dict):
        return errors + ['INVALID_DETAILS']
    fifo=details.get('fifo',{})
    stream=details.get('stream',{})
    clock=details.get('clocking',{})
    packet=details.get('packet_rules',{})
    csr=details.get('csr_transport',{})
    if fifo.get('depth_beats') != 32 or fifo.get('ordering') != 'FIFO' or fifo.get('bypass') is not False or fifo.get('overflow_behavior') != 'BACKPRESSURE':
        errors.append('FIFO_CONTRACT_MISMATCH')
    if stream.get('data_width') != 64 or stream.get('keep_width') != 8 or stream.get('transfer') != 'rising_edge_valid_and_ready' or stream.get('stall_stability') is not True:
        errors.append('STREAM_CONTRACT_MISMATCH')
    if clock.get('domains') != 1 or clock.get('reset') != 'synchronous_active_low':
        errors.append('CLOCK_CONTRACT_MISMATCH')
    if packet.get('nonlast_keep') != 255 or packet.get('last_keep_legal') != [1,3,7,15,31,63,127,255]:
        errors.append('PACKET_CONTRACT_MISMATCH')
    if csr.get('transport') != 'simple_single_cycle_not_axi' or csr.get('address_width') != 8:
        errors.append('CSR_CONTRACT_MISMATCH')
    regs=csr.get('registers')
    if not isinstance(regs,list) or len(regs)!=5 or set(r.get('offset') for r in regs if isinstance(r,dict))!={0,4,8,12,16}:
        errors.append('CSR_REGISTER_SET_MISMATCH')
    else:
        for r in regs:
            if not all(k in r for k in ('name','offset','width','access','reset','behavior')) or r['width']!=32 or r['access'] not in ('RO','RW') or not r['behavior']:
                errors.append('CSR_FIELD_INCOMPLETE')
    if proposal.get('verification_ids') != [f'V{x:02d}' for x in range(1,11)]:
        errors.append('VERIFICATION_OBLIGATIONS_INCOMPLETE')
    # Do not equate a structured checklist with a full semantic proof.
    if proposal.get('semantic_qualification') != 'REQUIRES_INDEPENDENT_REVIEW':
        errors.append('QUALIFICATION_STATUS_INVALID')
    forbidden=re.compile(r'\b(TBD|UNKNOWN|UNRESOLVED)\b',re.I)
    if forbidden.search(json.dumps(choices)) or forbidden.search(json.dumps(details)):
        errors.append('UNRESOLVED_SLICE_BEHAVIOR')
    return errors


def prepare_review(parent: Dict[str,Any], proposal: Dict[str,Any]) -> Dict[str,Any]:
    problems=validate_proposal(parent, proposal)
    return {'format':'silicana-microarch-review-v0.1','proposal_sha256':canonical_hash(proposal),
            'parent_engineering_digest':parent.get('engineering_digest'),
            'mechanical_gate':'PASS' if not problems else 'FAIL',
            'issues':problems,'independent_semantic_review':'NOT_PERFORMED',
            'decision':'PENDING_FOUNDER_REVIEW', 'implementation_authorized':False,
            'dmc_dispatch_authorized':False,
            'note':'A mechanical preflight pass is not independent semantic qualification or approval.'}


def apply_reviewed_writeback(parent:Dict[str,Any],proposal:Dict[str,Any],review:Dict[str,Any],approval:Dict[str,Any]) -> Dict[str,Any]:
    """Demo-able write-back only with explicit matching founder + independent reviewer attestations.

    Inserts typed candidate DECISION nodes, not implementation authority. Designed to
    be demonstrable with synthetic approvals; actual SW-1 remains unmodified.
    """
    problems=validate_proposal(parent,proposal)
    if problems: raise ElaborationError('Preflight failed: '+','.join(problems))
    proposal_sha=canonical_hash(proposal)
    if review.get('proposal_sha256') != proposal_sha or review.get('mechanical_gate')!='PASS' or review.get('parent_engineering_digest')!=parent['engineering_digest']:
        raise ElaborationError('Review identity or mechanical qualification mismatch')
    if review.get('independent_semantic_review')!='PASS' or review.get('decision')!='RECOMMEND_ACCEPT_RESEARCH':
        raise ElaborationError('Independent semantic review not accepted')
    if review.get('reviewer_id') in (None,'','founder') or not review.get('review_evidence_ref'):
        raise ElaborationError('Independent reviewer identity or evidence missing')
    if approval.get('authority_role')!='FOUNDER' or not approval.get('approver_id') or approval.get('proposal_sha256')!=proposal_sha or approval.get('decision')!='APPROVE_RESEARCH_ELABORATION' or not approval.get('approval_record_id'):
        raise ElaborationError('Founder approval absent, incomplete, or wrong proposal')
    if approval.get('approval_record_id') == review.get('review_evidence_ref'):
        raise ElaborationError('Review and approval records must be distinct')
    out=copy.deepcopy(parent)
    current={n['id'] for n in out['nodes']}
    for key in REQUIRED_CHOICES:
        node_id='DECISION:SLC002:'+key
        if node_id in current:raise ElaborationError('Write-back already applied: '+node_id)
        choice=proposal['choices'][key]
        out['nodes'].append({'id':node_id,'kind':'DECISION','name':'SLC002 '+key+' '+choice['decision'],
            'status':'CANDIDATE','origin':'ENGINEERING_PROPOSAL','source_refs':[], 'source_line':None,
            'data':{'research_only':True,'proposal_sha256':proposal_sha,'review_evidence_ref':review['review_evidence_ref'],
                    'founder_approval_record_id':approval['approval_record_id'],
                    'decision':choice['decision'],'rationale':choice['rationale'],
                    'microarch_artifact_id':proposal['artifact_id'],'authority_scope':'RESEARCH_ELABORATION_ONLY'}})
        out['edges'].append({'id':'EDGE:SLC002:'+key,'kind':'RELATED_TO','src':node_id,
                 'dst':proposal['choice_owner'][key], 'data':{}, 'source_refs':[], 'source_line':None})
    out['revision']=parent['revision']+1
    out['engineering_digest']=engineering_digest(out)
    # Cannot promote maturity or any authority flags.
    if out['authorizations']!=parent['authorizations'] or out['maturity']!=parent['maturity'] or out['coverage']!=parent['coverage']:
        raise ElaborationError('Unpermitted authority or coverage change')
    failures=[x for x in validate(out) if x.get('severity')=='ERROR']
    if failures:raise ElaborationError('Result invalid: '+repr(failures))
    return out
