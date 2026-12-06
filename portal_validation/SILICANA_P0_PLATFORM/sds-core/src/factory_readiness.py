"""I2.9: read-only SDS-to-governor preflight. No factory, jobs or dispatch."""
from __future__ import annotations
import copy
from typing import Any, Dict, List
from engineering import engineering_digest, sha256_hex
from subsystem_proof import analyze_subsystem
from integration_closure import audit_integration


def evaluate_governor_interface(sds: Dict[str,Any], *, scopes: Dict[str,List[str]],
                                expected_revision:int, expected_engineering_digest:str) -> Dict[str,Any]:
    snapshot=copy.deepcopy(sds)
    proof=analyze_subsystem(snapshot,scopes=scopes,expected_revision=expected_revision,
                            expected_engineering_digest=expected_engineering_digest)
    # Scope-level closure includes opt-in assessments; UNASSESSED is never fully qualified.
    audits={name:audit_integration(snapshot,scope_node_ids=scope)
            for name,scope in sorted(scopes.items())}
    all_eligible=proof['summary']['all_specifications_eligible']
    coverage_reasons={name:sorted({f['code'] for f in audit['findings']})
                      for name,audit in audits.items()}
    all_assessed=all(a['blocker_count']==0 and a['unassessed_count']==0 for a in audits.values())
    result={'format':'silicana-i29-governor-preflight-v0.1',
            'source':{'project_id':snapshot.get('project_id'),'revision':snapshot.get('revision'),
                      'engineering_digest':engineering_digest(snapshot)},
            'work_package_definitions':proof['scope_packages'],
            'cross_pipeline_obligations':proof['cross_scope_obligations'],
            'scope_audits':audits,'scope_findings':coverage_reasons,
            'summary':{'bounded_specification_eligible':all_eligible,
                       'all_extended_contract_domains_assessed':all_assessed,
                       'source_revision_pins_valid':(expected_revision==snapshot.get('revision') and
                                                     expected_engineering_digest==engineering_digest(snapshot)),
                       'governor_synchronization_review_required':proof['summary']['governor_review_required'],
                       'dispatch_authorized':False,
                       'factory_ready':False},
            'unimplemented':['independent upstream source ingestion/verification','complete full-chip source fidelity',
                             'real execution governor and DMC','GitHub issue/PR/QA feedback','EDA tools, RTL and signoff',
                             'production evidence custody and identity'],
            'note':'Information-only interface for a future governor; not a manufacturing readiness claim.'}
    result['report_digest']=sha256_hex(result)
    return result
