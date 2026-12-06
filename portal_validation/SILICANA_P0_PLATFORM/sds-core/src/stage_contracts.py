"""G1.1: SDS-owned, versioned activity-stage contracts (bounded research interface).

Contract facts remain in the canonical SDS. Governor consumes deep-copied pinned
projections. Evidence and reviews are untrusted prototype assertions, not custody.
"""
from __future__ import annotations
import copy
from typing import Any, Dict, List
from engineering import engineering_digest, scoped_dependency_fingerprint, sha256_hex
from evidence_metrics import validate_metric_rule, EvidenceMetricError

ACTIVITIES=frozenset({'MICROARCHITECTURE','RTL','SYNTHESIS','PHYSICAL','INTEGRATION'})

class StageContractError(ValueError): pass

def check_stage_contracts(sds: Dict[str,Any])->List[str]:
    problems=[]
    contracts=sds.get('stage_contracts',[])
    if not isinstance(contracts,list):return ['stage_contracts must be a list']
    if contracts and sds.get('schema_version')!='silicana-sds-v0.5':
        problems.append('stage contracts require SDS v0.5')
    node_ids={n.get('id') for n in sds.get('nodes',[])}
    seen=set()
    for i,c in enumerate(contracts):
        path=f'stage_contracts[{i}]'
        if not isinstance(c,dict):problems.append(f'{path} must be an object');continue
        required={'id','source_revision','activity','scope_node_ids','entry_obligations','exit_obligations','reviewer_role','allow_provisional','permitted_freedoms'}
        if required-set(c):problems.append(f'{path} missing fields {sorted(required-set(c))}');continue
        if set(c)-required:problems.append(f'{path} has unknown fields {sorted(set(c)-required)}')
        if not isinstance(c['id'],str) or not c['id'].strip() or c['id'] in seen:problems.append(f'{path} id missing or duplicated')
        seen.add(c['id'])
        if type(c['source_revision']) is not int or c['source_revision']!=sds.get('revision'):problems.append(f'{path} source revision mismatch')
        if c['activity'] not in ACTIVITIES:problems.append(f'{path} unknown activity')
        scope=c['scope_node_ids']
        if not isinstance(scope,list) or not scope or any(not isinstance(x,str) or x not in node_ids for x in scope) or len(scope)!=len(set(scope)):
            problems.append(f'{path} scope invalid')
        if not isinstance(c['reviewer_role'],str) or not c['reviewer_role'].strip():problems.append(f'{path} reviewer role missing')
        if type(c['allow_provisional']) is not bool:problems.append(f'{path} allow_provisional must be boolean')
        if not isinstance(c['permitted_freedoms'],list) or any(not isinstance(x,str) or not x.strip() for x in c['permitted_freedoms']):problems.append(f'{path} permitted_freedoms invalid')
        for typ in ('entry_obligations','exit_obligations'):
            obligations=c[typ]
            if not isinstance(obligations,list) or not obligations:problems.append(f'{path} {typ} must be nonempty');continue
            keys=[]
            for o in obligations:
                if not isinstance(o,dict) or set(o)!={'id','evidence_kind','acceptance_rule'}:
                    problems.append(f'{path} {typ} requires id/evidence_kind/acceptance_rule');continue
                if any(not isinstance(o[k],str) or not o[k].strip() for k in ('id','evidence_kind')):
                    problems.append(f'{path} {typ} invalid obligation')
                try: validate_metric_rule(o.get('acceptance_rule'))
                except EvidenceMetricError as exc:problems.append(f'{path} {typ} invalid acceptance rule: {exc}')
                keys.append(o.get('id'))
            if len(keys)!=len(set(keys)):problems.append(f'{path} duplicate {typ} IDs')
    return problems

def project_stage_contract(sds:Dict[str,Any], *,contract_id:str, scope_node_ids:List[str],activity:str,
                           expected_revision:int,expected_engineering_digest:str)->Dict[str,Any]:
    issues=check_stage_contracts(sds)
    if issues:raise StageContractError('; '.join(issues))
    if (sds.get('revision')!=expected_revision or engineering_digest(sds)!=expected_engineering_digest
            or sds.get('engineering_digest')!=expected_engineering_digest):
        raise StageContractError('SDS revision or engineering digest is stale')
    matches=[x for x in sds.get('stage_contracts',[]) if x['id']==contract_id]
    if len(matches)!=1:raise StageContractError('Unknown or duplicate SDS stage contract')
    contract=matches[0]
    if contract['activity']!=activity or sorted(contract['scope_node_ids'])!=sorted(scope_node_ids):
        raise StageContractError('Activity/scope not authorized by stage contract')
    if activity == 'MICROARCHITECTURE':
        # Independently enforce EU readiness at the activity boundary, even
        # if an older scope authority projection exists. Draft SDS remains valid.
        from engineering_units import check_eu_elaboration_surface
        eu_issues = check_eu_elaboration_surface(sds, scope_node_ids)
        if eu_issues:
            raise StageContractError('EU microarchitecture contract surface blocked: ' +
                                     '; '.join(f"{x['code']}:{x['where']}" for x in eu_issues))
    fp=scoped_dependency_fingerprint(sds,scope_node_ids)
    result={'contract':copy.deepcopy(contract),'sds_revision':expected_revision,
            'sds_engineering_digest':expected_engineering_digest,'scope_fingerprint':fp}
    result['contract_digest']=sha256_hex(result)
    return result
