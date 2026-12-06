"""G1 research governor: a non-dispatching, SDS-pinned activity control simulator.

The canonical SDS, scoped grants, and work-package projections remain the only
engineering authority. G1 owns ephemeral execution states, not design facts.

Stage policies supplied here are *simulation inputs*, not an authenticated SDS
source. Until stage profiles are actually governed and qualified in SDS, G1 may
simulate state transitions but cannot authorize a real engineering job.
"""
from __future__ import annotations

import copy
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Tuple

from engineering import engineering_digest, scoped_dependency_fingerprint, DependencyClosureError, sha256_hex
from integration_closure import evaluate_change_impact
from work_packages import project_work_package
from stage_contracts import project_stage_contract, StageContractError
from evidence_metrics import evaluate_metric_report, EvidenceMetricError
from evidence_attestation import verify_report_attestation, AttestationError

STAGES = frozenset({'MICROARCHITECTURE', 'RTL', 'SYNTHESIS', 'PHYSICAL', 'INTEGRATION'})
STATES = frozenset({'BLOCKED', 'AUTHORIZED', 'IN_PROGRESS', 'PROVISIONAL', 'UNDER_REVIEW', 'ACCEPTED', 'STALE'})

class GovernorError(ValueError):
    pass

@dataclass(frozen=True)
class StagePolicy:
    """Non-authoritative test policy; never grants real dispatch rights."""
    activity: str
    entry_evidence: Tuple[str, ...]
    exit_evidence: Tuple[str, ...]
    allow_provisional: bool = False

    def __post_init__(self):
        if self.activity not in STAGES:
            raise GovernorError('Unknown activity')
        if not self.entry_evidence or not self.exit_evidence:
            raise GovernorError('Entry and exit evidence obligations must be declared')
        if any(not isinstance(x, str) or not x for x in self.entry_evidence + self.exit_evidence):
            raise GovernorError('Evidence obligation IDs must be nonempty strings')
        if len(set(self.entry_evidence)) != len(self.entry_evidence) or len(set(self.exit_evidence)) != len(self.exit_evidence):
            raise GovernorError('Duplicate evidence obligations')

@dataclass
class Activity:
    activity_id: str
    scope_node_ids: Tuple[str, ...]
    policy: StagePolicy
    state: str = 'BLOCKED'
    package_digest: str = ''
    engineering_digest: str = ''
    scope_fingerprint: str = ''
    entry_evidence: Dict[str, str] = field(default_factory=dict)
    exit_evidence: Dict[str, str] = field(default_factory=dict)
    blockers: List[str] = field(default_factory=list)
    governed_contract: Dict[str,Any] = field(default_factory=dict)

class GovernorG1:
    """In-memory controlled lifecycle simulator; no external actions, no dispatch.

    No acceptance without explicit evidence refs, pinned same-source revision and
    external review confirmation.  Evidence refs are not custody-validated; all
    positive transitions are only simulation observations.
    """
    def __init__(self, sds: Dict[str, Any], *, evidence_trust_store=None):
        self._evidence_trust_store = copy.deepcopy(evidence_trust_store or {})
        self._sds = copy.deepcopy(sds)
        self._revision = sds.get('revision')
        self._digest = engineering_digest(sds)
        self.activities: Dict[str, Activity] = {}
        self.events: List[Dict[str, Any]] = []

    def _emit(self, ident: str, name: str, **data):
        event = {'sequence': len(self.events)+1, 'activity_id': ident, 'event': name, 'details': copy.deepcopy(data)}
        event['event_digest'] = sha256_hex(event)
        self.events.append(event)

    def _package(self, act: Activity):
        return project_work_package(self._sds,
            scope_node_ids=list(act.scope_node_ids), expected_revision=self._revision,
            expected_engineering_digest=self._digest, package_id=act.activity_id)

    def register(self, activity_id: str, scope_node_ids: List[str], policy: StagePolicy) -> Dict[str, Any]:
        if not isinstance(activity_id, str) or not activity_id.strip() or activity_id in self.activities:
            raise GovernorError('Activity ID must be unique and nonempty')
        if not isinstance(scope_node_ids, list) or not scope_node_ids or len(scope_node_ids)!=len(set(scope_node_ids)):
            raise GovernorError('Scope IDs must be a unique nonempty list')
        act = Activity(activity_id, tuple(sorted(scope_node_ids)), policy)
        package = self._package(act)
        act.package_digest = package['package_digest']
        act.engineering_digest = self._digest
        act.scope_fingerprint = scoped_dependency_fingerprint(self._sds,list(act.scope_node_ids))
        act.blockers = sorted({b['code'] for b in package['governance']['blockers']})
        if package['governance']['state']!='SPECIFICATION_ELIGIBLE':
            act.blockers.append('SDS_SCOPE_NOT_ELIGIBLE')
        # No G1 stage contract is considered authoritative yet. Always start BLOCKED.
        act.blockers.append('ENTRY_EVIDENCE_PENDING')
        act.blockers.append('G1_POLICY_NOT_SDS_GOVERNED')
        act.blockers=sorted(set(act.blockers))
        self.activities[activity_id]=act
        self._emit(activity_id,'REGISTERED',state=act.state,blockers=act.blockers)
        return self.snapshot(activity_id)

    def register_governed(self, activity_id: str, scope_node_ids: List[str], *,
                          stage_contract_id: str, activity: str) -> Dict[str,Any]:
        """Bind a pinned, SDS-native stage contract; no caller supplied stage policy."""
        try:
            contract=project_stage_contract(self._sds,contract_id=stage_contract_id,
                scope_node_ids=scope_node_ids,activity=activity,
                expected_revision=self._revision,expected_engineering_digest=self._digest)
        except StageContractError as exc:raise GovernorError(str(exc)) from exc
        c=contract['contract']
        policy=StagePolicy(activity,tuple(x['id'] for x in c['entry_obligations']),
                           tuple(x['id'] for x in c['exit_obligations']),c['allow_provisional'])
        result=self.register(activity_id,scope_node_ids,policy)
        act=self._get(activity_id)
        act.governed_contract=contract
        act.blockers=sorted(set(act.blockers)-{'G1_POLICY_NOT_SDS_GOVERNED'})
        self._emit(activity_id,'SDS_STAGE_CONTRACT_BOUND',contract_id=stage_contract_id,
                   contract_digest=contract['contract_digest'])
        return self.snapshot(activity_id)

    def _check_governed_pin(self,act:Activity)->Dict[str,Any]:
        if not act.governed_contract:raise GovernorError('SDS stage contract not bound')
        c=act.governed_contract['contract']
        try:
            current=project_stage_contract(self._sds,contract_id=c['id'],
                scope_node_ids=list(act.scope_node_ids),activity=act.policy.activity,
                expected_revision=self._revision,expected_engineering_digest=self._digest)
        except (StageContractError, Exception) as exc:
            act.state='STALE';raise GovernorError('SDS stage contract stale: '+str(exc)) from exc
        if current['contract_digest']!=act.governed_contract['contract_digest']:
            act.state='STALE';raise GovernorError('SDS stage contract changed')
        if self._package(act)['governance']['state']!='SPECIFICATION_ELIGIBLE':
            act.state='STALE';raise GovernorError('SDS work package authority/readiness invalid')
        return current

    def _validate_governed_evidence(self,act:Activity, evidence:Dict[str,Dict[str,Any]], phase:str):
        c=self._check_governed_pin(act)
        obligations=c['contract'][phase+'_obligations']
        if not isinstance(evidence,dict) or set(evidence)!={x['id'] for x in obligations}:
            raise GovernorError('Missing, extra or duplicate SDS-stage evidence obligation')
        for item in obligations:
            ref=evidence[item['id']]
            if not isinstance(ref,dict):raise GovernorError('Evidence record must be structured')
            required={'evidence_ref','evidence_kind','result','artifact_digest','tool_version',
                      'execution_context','sds_revision','sds_engineering_digest',
                      'scope_fingerprint','stage_contract_digest'}
            if not required.issubset(ref):raise GovernorError('Incomplete pinned stage evidence record')
            if any(not isinstance(ref[k],str) or not ref[k].strip() for k in
                   ('evidence_ref','evidence_kind','artifact_digest','tool_version','execution_context')):
                raise GovernorError('Missing evidence provenance/execution fields')
            if (ref['evidence_kind']!=item['evidence_kind']
                    or ref['sds_revision']!=self._revision
                    or ref['sds_engineering_digest']!=self._digest
                    or ref['scope_fingerprint']!=c['scope_fingerprint']
                    or ref['stage_contract_digest']!=c['contract_digest']):
                raise GovernorError('Evidence does not match required SDS stage contract and revision')
            if len(ref['artifact_digest'])!=64 or any(x not in '0123456789abcdef' for x in ref['artifact_digest']):
                raise GovernorError('Artifact digest must be a SHA-256 hex string')
            try:
                evaluate_metric_report(item['acceptance_rule'], ref, item['evidence_kind'])
                if isinstance(item['acceptance_rule'],dict) and item['acceptance_rule'].get('type')=='CONDITION_MATRIX':
                    verify_report_attestation(ref,self._evidence_trust_store)
            except (EvidenceMetricError,AttestationError) as exc:
                raise GovernorError('SDS stage metric evidence rejected: '+str(exc)) from exc
        return copy.deepcopy(evidence)

    def qualify_entry_governed(self, activity_id:str,evidence:Dict[str,Dict[str,Any]]):
        act=self._get(activity_id)
        if not act.governed_contract or act.state!='BLOCKED':
            raise GovernorError('SDS-governed entry requires a BLOCKED governed activity')
        checked=self._validate_governed_evidence(act,evidence,'entry')
        act.entry_evidence={k:sha256_hex(v) for k,v in checked.items()}
        act.blockers=['NON_DISPATCHING_RESEARCH_SIMULATION']
        act.state='AUTHORIZED';self._emit(activity_id,'SDS_ENTRY_QUALIFIED_SIMULATED',
                 stage_contract_digest=act.governed_contract['contract_digest'])
        return self.snapshot(activity_id)

    def submit_review_governed(self,activity_id:str,evidence:Dict[str,Dict[str,Any]]):
        act=self._get(activity_id)
        if not act.governed_contract or act.state not in ('IN_PROGRESS','PROVISIONAL'):
            raise GovernorError('SDS-governed review requires executing/provisional activity')
        checked=self._validate_governed_evidence(act,evidence,'exit')
        act.exit_evidence={k:sha256_hex(v) for k,v in checked.items()}
        act.state='UNDER_REVIEW';self._emit(activity_id,'SDS_EXIT_EVIDENCE_SUBMITTED',
                  evidence_digests=act.exit_evidence)
        return self.snapshot(activity_id)

    def accept_governed(self,activity_id:str,review:Dict[str,Any]):
        act=self._get(activity_id)
        if not act.governed_contract or act.state!='UNDER_REVIEW':
            raise GovernorError('SDS-governed acceptance requires UNDER_REVIEW')
        current=self._check_governed_pin(act)
        if not isinstance(review,dict):raise GovernorError('Reviewer record required')
        required={'review_id','reviewer_role','decision','sds_revision','sds_engineering_digest',
                  'stage_contract_digest','exit_evidence_digests'}
        if not required.issubset(review) or not isinstance(review['review_id'],str) or not review['review_id'].strip():
            raise GovernorError('Reviewer record incomplete')
        if (review['reviewer_role']!=current['contract']['reviewer_role']
                or review['decision']!='APPROVE'
                or review['sds_revision']!=self._revision
                or review['sds_engineering_digest']!=self._digest
                or review['stage_contract_digest']!=current['contract_digest']
                or review['exit_evidence_digests']!=act.exit_evidence):
            raise GovernorError('Reviewer decision not applicable to current SDS stage/evidence')
        act.state='ACCEPTED';self._emit(activity_id,'SDS_GOVERNED_SIMULATED_ACCEPTANCE',review_id=review['review_id'])
        return self.snapshot(activity_id)

    def qualify_entry(self, activity_id: str, evidence: Dict[str,str], *, simulation_policy_ack: bool=False):
        act=self._get(activity_id)
        if act.governed_contract: raise GovernorError('SDS-governed activity requires qualify_entry_governed')
        if act.state != 'BLOCKED':
            raise GovernorError('Entry qualification requires BLOCKED; STALE needs a new pinned approved SDS baseline')
        pkg=self._package(act)
        if pkg['governance']['state']!='SPECIFICATION_ELIGIBLE':
            raise GovernorError('Current SDS scope is blocked or authorization invalid')
        if scoped_dependency_fingerprint(self._sds,list(act.scope_node_ids))!=act.scope_fingerprint:
            raise GovernorError('Scope dependency fingerprint changed')
        if not simulation_policy_ack:
            raise GovernorError('Simulation-only stage policy must be acknowledged')
        required=set(act.policy.entry_evidence)
        if set(evidence)!=required or any(not isinstance(v,str) or not v.strip() for v in evidence.values()):
            raise GovernorError('Missing or unspecified entry evidence references')
        act.entry_evidence=copy.deepcopy(evidence)
        act.blockers=['NON_DISPATCHING_RESEARCH_SIMULATION']
        act.state='AUTHORIZED'
        self._emit(activity_id,'ENTRY_QUALIFIED_SIMULATED',stage=act.policy.activity)
        return self.snapshot(activity_id)

    def start(self, activity_id):
        act=self._get(activity_id)
        if act.state!='AUTHORIZED':
            raise GovernorError('Start requires AUTHORIZED')
        act.state='IN_PROGRESS'
        self._emit(activity_id,'SIMULATED_START')
        return self.snapshot(activity_id)

    def provisional(self, activity_id):
        act=self._get(activity_id)
        if act.state!='IN_PROGRESS' or not act.policy.allow_provisional:
            raise GovernorError('Provisional output requires IN_PROGRESS and permitted freedom')
        act.state='PROVISIONAL'; self._emit(activity_id,'PROVISIONAL_OUTPUT')
        return self.snapshot(activity_id)

    def submit_review(self, activity_id, evidence: Dict[str,str]):
        act=self._get(activity_id)
        if act.governed_contract: raise GovernorError('SDS-governed activity requires submit_review_governed')
        if act.state not in {'IN_PROGRESS','PROVISIONAL'}:
            raise GovernorError('Review submission requires running/provisional activity')
        required=set(act.policy.exit_evidence)
        if set(evidence)!=required or any(not isinstance(v,str) or not v.strip() for v in evidence.values()):
            raise GovernorError('Missing required exit evidence references')
        act.exit_evidence=copy.deepcopy(evidence)
        act.state='UNDER_REVIEW'; self._emit(activity_id,'REVIEW_REQUESTED')
        return self.snapshot(activity_id)

    def accept(self, activity_id, *, independent_review_confirmed: bool=False):
        act=self._get(activity_id)
        if act.governed_contract: raise GovernorError('SDS-governed activity requires accept_governed')
        if act.state!='UNDER_REVIEW' or not independent_review_confirmed:
            raise GovernorError('Acceptance requires UNDER_REVIEW and confirmed external review')
        if self._package(act)['governance']['state']!='SPECIFICATION_ELIGIBLE':
            act.state='STALE'; raise GovernorError('Source authorization invalid at acceptance')
        # This is only a simulated acceptance; evidence provenance/custody not verified.
        act.state='ACCEPTED'; self._emit(activity_id,'SIMULATED_ACCEPTANCE')
        return self.snapshot(activity_id)

    def propose_change(self, proposed_sds: Dict[str,Any], *, dependency_mapping_complete: bool=False):
        """No SDS mutation: fail-conservative impact proposal and simulated selective holds."""
        if proposed_sds.get('project_id')!=self._sds.get('project_id'):
            raise GovernorError('Change belongs to different product')
        if not isinstance(proposed_sds.get('revision'),int) or proposed_sds['revision']<=self._revision:
            raise GovernorError('Proposed SDS must advance revision')
        if not isinstance(dependency_mapping_complete,bool):
            raise GovernorError('Dependency confidence must be explicit')
        scopes={ident:list(act.scope_node_ids) for ident,act in self.activities.items()}
        if scopes:
            try:
                report=evaluate_change_impact(self._sds,proposed_sds,scopes=scopes)
                affected=set(report['affected_scope_names'])
            except Exception:
                report={'error':'DEPENDENCY_EVALUATION_FAILED'}
                affected=set(scopes)
        else:
            report={'scope_results':[]}; affected=set()
        if not dependency_mapping_complete:
            # Incomplete graph means cannot assert any scope is unaffected.
            affected=set(scopes)
        for ident in sorted(affected):
            act=self.activities[ident]
            act.state='STALE'
            act.blockers=sorted(set(act.blockers+['RECONCILIATION_REQUIRED']))
            self._emit(ident,'CHANGE_HOLD',reason='INCOMPLETE_DEPENDENCY_MAPPING' if not dependency_mapping_complete else 'DEPENDENCY_CHANGE')
        return {'affected_activity_ids':sorted(affected),
                'unaffected_activity_ids':sorted(set(scopes)-affected),
                'impact_report':report,
                'change_approved':False,'sds_mutated':False,
                'dispatch_authorized':False}

    def snapshot(self, activity_id):
        act=self._get(activity_id)
        return {'activity_id':act.activity_id,'stage':act.policy.activity,
                'scope_node_ids':list(act.scope_node_ids),'state':act.state,
                'sds_revision':self._revision,'sds_engineering_digest':act.engineering_digest,
                'sds_scope_fingerprint':act.scope_fingerprint,'package_digest':act.package_digest,
                'blockers':list(act.blockers),
                'stage_contract_digest':act.governed_contract.get('contract_digest') if act.governed_contract else None,
                'dispatch_authorized':False,
                'production_acceptance':False}

    def _get(self, activity_id):
        if activity_id not in self.activities: raise GovernorError('Unknown activity')
        return self.activities[activity_id]
