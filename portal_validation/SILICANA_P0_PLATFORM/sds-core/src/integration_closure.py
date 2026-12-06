"""I2.8: conservative non-mutating integration conflict / gap and change-impact ledger.

A closure report is a read-only diagnosis, not an approval or proposed revision.
"""
from __future__ import annotations
import copy
from typing import Any, Dict, List
from engineering import sha256_hex, engineering_digest, scoped_dependency_fingerprint, DependencyClosureError
from contract_completeness import evaluate_implementation_completeness
from contract_profiles import evaluate_contract_profiles
from exact_integration import evaluate_exact_integration
from work_packages import project_work_package
from unified_sds import validate


def audit_integration(sds: Dict[str, Any], *, scope_node_ids: List[str]) -> Dict[str, Any]:
    source=copy.deepcopy(sds)
    nodes={n['id']:n for n in source.get('nodes',[])}
    ids=sorted(set(scope_node_ids))
    if not ids or len(ids)!=len(scope_node_ids) or any(n not in nodes for n in ids):
        raise ValueError('Scope must comprise unique, existing SDS node IDs')
    findings=[]
    def add(code,detail,refs,classification='BLOCKER'):
        findings.append({'code':code,'classification':classification,'detail':str(detail),
                         'affected_node_ids':sorted(set(refs))})
    for f in evaluate_implementation_completeness(source,ids).blockers:
        add('CONTRACT_'+f.area.upper(),f.message,list(f.node_ids))
    for f in evaluate_contract_profiles(source,ids):
        if f.severity=='BLOCKER':add('PROFILE_'+f.area.upper(),f.message,[f.node_id])
    for f in evaluate_exact_integration(source,ids):
        if f.severity=='BLOCKER':add('INTEGRATION_'+f.area.upper(),f.message,[f.node_id])
    for f in validate(source):
        if f.get('severity')=='ERROR':add('SCHEMA_OR_MODEL',f.get('detail',''),ids)
    for nid in ids:
        n=nodes[nid]
        if n.get('status')=='UNRESOLVED' or n.get('kind')=='OPEN_QUESTION':
            add('UNRESOLVED_SCOPE_FACT',nid,[nid])
        if (n.get('data') or {}).get('contract_profile') is None:
            add('ADVANCED_PROFILE_UNASSESSED','Extended semiconductor domains not assessed', [nid], 'UNASSESSED')
        if (n.get('data') or {}).get('integration_contract_profile') is None:
            add('EXACT_INTEGRATION_UNASSESSED','Exact integration contract not assessed',[nid], 'UNASSESSED')
    # Do not assert fully ready if advanced domains remain unassessed.
    findings=sorted(findings,key=lambda x:(x['classification'],x['code'],x['affected_node_ids'],x['detail']))
    result={'format':'silicana-i28-integration-closure-ledger-v0.1',
            'project_id':source.get('project_id'),'revision':source.get('revision'),
            'engineering_digest':engineering_digest(source),'scope_node_ids':ids,
            'findings':findings,'blocker_count':sum(f['classification']=='BLOCKER' for f in findings),
            'unassessed_count':sum(f['classification']=='UNASSESSED' for f in findings),
            'full_semiconductor_closure_claim':False,
            'note':'Specification diagnostics, no automatic closure, approvals, IP rights or tool qualification.'}
    result['report_digest']=sha256_hex(result)
    return result


def evaluate_change_impact(before: Dict[str,Any], after: Dict[str,Any], *,
                           scopes: Dict[str,List[str]]) -> Dict[str,Any]:
    """Examine actual before/after SDS snapshots, using current work-package projections."""
    if not isinstance(scopes,dict) or not scopes:
        raise ValueError('Nonempty named scopes required')
    a=copy.deepcopy(before); b=copy.deepcopy(after)
    if a.get('project_id')!=b.get('project_id'):
        raise ValueError('Cannot compare unrelated projects')
    if a.get('revision')==b.get('revision') and engineering_digest(a)!=engineering_digest(b):
        raise ValueError('Changed engineering content without new revision')
    results=[]
    for name,scope in sorted(scopes.items()):
        old=project_work_package(a,scope_node_ids=scope,expected_revision=a['revision'],
                                 expected_engineering_digest=engineering_digest(a))
        new=project_work_package(b,scope_node_ids=scope,expected_revision=b['revision'],
                                 expected_engineering_digest=engineering_digest(b))
        old_fp=old['source']['projection_fingerprint']; new_fp=new['source']['projection_fingerprint']
        # Projection includes adjacent, read-only boundary nodes, so its digest
        # can change without invalidating a scope's directional inputs.
        # Gate-impact must follow the SAME directed closure as I1 authority.
        try:
            changed=(scoped_dependency_fingerprint(a,scope)!=scoped_dependency_fingerprint(b,scope))
        except DependencyClosureError:
            changed=True
        results.append({'scope_name':name,'scope_node_ids':sorted(scope),
                        'changed_projection':old_fp!=new_fp,'affected_dependency_closure':changed,
                        'authorization_before':old['governance']['implementation_authorized'],
                        'authorization_after':new['governance']['implementation_authorized'],
                        'eligibility_before':old['governance']['state'],
                        'eligibility_after':new['governance']['state'],
                        'action':'RECONCILIATION_REVIEW' if changed else 'NO_PROJECTION_CHANGE',
                        'governor_dispatch_authorized':False})
    result={'format':'silicana-i28-change-impact-v0.1',
            'before_digest':engineering_digest(a),'after_digest':engineering_digest(b),
            'affected_scope_names':[r['scope_name'] for r in results if r['affected_dependency_closure']],
            'scope_results':results,
            'note':'Conservative diff report; does not grant permission to resume any work.'}
    result['report_digest']=sha256_hex(result)
    return result
