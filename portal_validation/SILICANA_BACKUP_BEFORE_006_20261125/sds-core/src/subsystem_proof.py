"""I2.4 bounded subsystem integration proof for the existing canonical SDS.

Read-only governor-facing analysis of multiple I2.3 work-package definitions.
Not a DMC, scheduler, dispatch authorization, chip implementation, or signoff.
"""
from __future__ import annotations

import copy
from typing import Any, Dict, List
from engineering import sha256_hex, engineering_digest
from work_packages import project_work_package, WorkPackageInputError


class SubsystemProofInputError(ValueError):
    pass


def analyze_subsystem(sds: Dict[str, Any], *, scopes: Dict[str, List[str]],
                      expected_revision: int, expected_engineering_digest: str) -> Dict[str, Any]:
    """Project non-dispatchable work packages with explicit pairwise governor obligations.

    Shared dependencies indicate a synchronization question, not a proof of
    concurrency safety. Directional relationships require sequencing/review;
    no scheduling decision is made here.
    """
    if not isinstance(scopes, dict) or len(scopes) < 2:
        raise SubsystemProofInputError('At least two named engineering scopes required')
    if any(not isinstance(k, str) or not k.strip() or not isinstance(v, list) or not v
           for k, v in scopes.items()):
        raise SubsystemProofInputError('Scopes must have nonempty names and node ID lists')
    names = sorted(scopes)
    owners = {}
    for name in names:
        for nid in scopes[name]:
            if nid in owners:
                raise SubsystemProofInputError(f'Overlapping assignment of {nid} to {owners[nid]} and {name}')
            owners[nid] = name

    snapshot = copy.deepcopy(sds)
    packages = {}
    for name in names:
        try:
            packages[name] = project_work_package(
                snapshot, scope_node_ids=scopes[name], expected_revision=expected_revision,
                expected_engineering_digest=expected_engineering_digest,
                package_id=f'I24-{name}')
        except WorkPackageInputError as e:
            raise SubsystemProofInputError(str(e)) from e

    boundaries = []
    for i, a in enumerate(names):
        for b in names[i+1:]:
            aa, bb = packages[a]['specification'], packages[b]['specification']
            a_up = set(aa['upstream_dependency_node_ids'])
            b_up = set(bb['upstream_dependency_node_ids'])
            a_own, b_own = set(scopes[a]), set(scopes[b])
            a_requires_b = sorted(a_up & b_own)
            b_requires_a = sorted(b_up & a_own)
            shared_inputs = sorted(a_up & b_up)
            touched = sorted({e['id'] for e in snapshot.get('edges', [])
                              if (e.get('src') in a_own and e.get('dst') in b_own)
                              or (e.get('src') in b_own and e.get('dst') in a_own)})
            if a_requires_b or b_requires_a or shared_inputs or touched:
                boundaries.append({
                    'scopes': [a, b],
                    'a_requires_b_nodes': a_requires_b,
                    'b_requires_a_nodes': b_requires_a,
                    'shared_upstream_node_ids': shared_inputs,
                    'direct_cross_scope_edge_ids': touched,
                    'governor_action': 'SYNCHRONIZATION_AND_DEPENDENCY_REVIEW_REQUIRED',
                    'note': 'Shared closure is conservatively reported; not evidence of a true resource contention',
                })

    eligible = [name for name in names
                if packages[name]['governance']['state'] == 'SPECIFICATION_ELIGIBLE']
    blocked = [name for name in names if name not in eligible]
    result = {
        'format': 'silicana-i24-bounded-subsystem-proof-v0.1',
        'source': {'schema_version': snapshot.get('schema_version'),
                   'project_id': snapshot.get('project_id'),
                   'revision': snapshot.get('revision'),
                   'engineering_digest': engineering_digest(snapshot),
                   'requested_revision': expected_revision,
                   'requested_engineering_digest': expected_engineering_digest},
        'scope_packages': packages,
        'cross_scope_obligations': boundaries,
        'summary': {'eligible_specification_scopes': eligible,
                    'blocked_specification_scopes': blocked,
                    'all_specifications_eligible': not blocked,
                    'governor_review_required': bool(boundaries),
                    'dispatch_authorized': False},
        'limitations': 'Synthetic, source-projected contract demonstration; no actual parallel execution, RTL, EDA, DMC, or signoff.'
    }
    result['report_digest'] = sha256_hex(result)
    return result


def compare_subsystem_revisions(before: Dict[str, Any], after: Dict[str, Any], *,
                                scopes: Dict[str, List[str]]) -> Dict[str, Any]:
    """Compare two *actual snapshots*, never infer an approval or an executable plan."""
    old = analyze_subsystem(before, scopes=scopes, expected_revision=before['revision'],
                            expected_engineering_digest=engineering_digest(before))
    new = analyze_subsystem(after, scopes=scopes, expected_revision=after['revision'],
                            expected_engineering_digest=engineering_digest(after))
    changes = []
    for name in sorted(scopes):
        a, b = old['scope_packages'][name], new['scope_packages'][name]
        if (a['source']['projection_fingerprint'] != b['source']['projection_fingerprint']
                or a['governance']['state'] != b['governance']['state']):
            changes.append({
                'scope': name, 'old_state': a['governance']['state'],
                'new_state': b['governance']['state'],
                'old_implementation_authorized': a['governance']['implementation_authorized'],
                'new_implementation_authorized': b['governance']['implementation_authorized'],
                'new_blocker_codes': sorted({x['code'] for x in b['governance']['blockers']}),
                'projection_changed': a['source']['projection_fingerprint'] != b['source']['projection_fingerprint'],
            })
    result = {
        'format': 'silicana-i24-subsystem-revision-comparison-v0.1',
        'before_digest': old['report_digest'], 'after_digest': new['report_digest'],
        'affected_scopes': changes,
        'note': 'Comparison only; governor must reconcile and independently authorize any resumed work.'
    }
    result['comparison_digest'] = sha256_hex(result)
    return result
