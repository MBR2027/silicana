"""G1 research governor: a non-dispatching, SDS-pinned activity control simulator.

The canonical SDS, scoped grants, and work-package projections remain the only
engineering authority. G1 owns ephemeral execution states, not design facts.

Stage policies supplied here are *simulation inputs*, not an authenticated SDS
source. Until stage profiles are actually governed and qualified in SDS, G1 may
simulate state transitions but cannot authorize a real engineering job.
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from engineering import engineering_digest, scoped_dependency_fingerprint, DependencyClosureError, sha256_hex
from integration_closure import evaluate_change_impact
from work_packages import project_work_package
from stage_contracts import project_stage_contract, StageContractError
from evidence_metrics import evaluate_metric_report, EvidenceMetricError
from evidence_attestation import verify_report_attestation, AttestationError

STAGES = frozenset({'MICROARCHITECTURE', 'RTL', 'SYNTHESIS', 'PHYSICAL', 'INTEGRATION'})
STATES = frozenset({'BLOCKED', 'AUTHORIZED', 'IN_PROGRESS', 'PROVISIONAL', 'UNDER_REVIEW', 'ACCEPTED', 'STALE'})
FULL_SHA256 = re.compile(r'^sha256:[0-9a-f]{64}$')

class GovernorError(ValueError):
    pass

@dataclass(frozen=True)
class UnitActivityKey:
    """Runtime identity; its revision is NOT the canonical SDS revision."""
    unit_id: str
    activity: str
    revision: str

    def __post_init__(self):
        if not isinstance(self.unit_id, str) or not self.unit_id.strip():
            raise GovernorError('Unit ID required')
        if self.activity not in STAGES:
            raise GovernorError('Unknown unit activity')
        if not isinstance(self.revision, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*', self.revision):
            raise GovernorError('Unit activity revision must be a nonempty opaque ID')

@dataclass(frozen=True)
class ProvisionalLease:
    """Exact upstream runtime output pin and explicit downstream assumption."""
    upstream: UnitActivityKey
    artifact_digest: str
    assumption_id: str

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
    unit_key: Optional[UnitActivityKey] = None
    artifact_digest: str = ''
    provisional_leases: List[ProvisionalLease] = field(default_factory=list)
    stale_reasons: List[str] = field(default_factory=list)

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
        self.unit_activity_index: Dict[UnitActivityKey, str] = {}
        self.unit_activity_successors: Dict[UnitActivityKey, UnitActivityKey] = {}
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

    def register_unit_activity(self, unit_id: str, activity: str, unit_revision: str, *,
                               scope_node_ids: List[str], stage_contract_id: Optional[str] = None,
                               simulation_policy: Optional[StagePolicy] = None,
                               simulation_only_ack: bool = False,
                               supersedes: Optional[UnitActivityKey] = None) -> Dict[str, Any]:
        """Register an EU-scoped tuple on G1; never authorizes execution by itself.

        Real governed registration requires a pinned SDS stage contract. The
        simulation-policy path is explicitly opt-in and remains non-dispatching.
        A new revision of an existing EU/stage must identify its predecessor.
        """
        key = UnitActivityKey(unit_id, activity, unit_revision)
        by = {n['id']: n for n in self._sds.get('nodes', [])}
        if by.get(unit_id, {}).get('kind') != 'ENGINEERING_UNIT':
            raise GovernorError('Tuple unit must be a canonical SDS ENGINEERING_UNIT')
        if not isinstance(scope_node_ids, list) or unit_id not in scope_node_ids:
            raise GovernorError('EU tuple scope must include the canonical unit')
        if key in self.unit_activity_index:
            raise GovernorError('Duplicate unit/activity/revision tuple')
        predecessors = [k for k in self.unit_activity_index
                        if k.unit_id == unit_id and k.activity == activity and k != key]
        if predecessors and (supersedes not in predecessors):
            raise GovernorError('A new same-unit/stage revision requires an exact predecessor pin')
        if not predecessors and supersedes is not None:
            raise GovernorError('Unknown predecessor tuple')
        if supersedes is not None and supersedes in self.unit_activity_successors:
            raise GovernorError('Predecessor tuple already superseded; branch requires separate governance')
        if (stage_contract_id is None) == (simulation_policy is None):
            raise GovernorError('Specify exactly one governed contract or simulation policy')
        if simulation_policy is not None:
            if not simulation_only_ack or not isinstance(simulation_policy, StagePolicy):
                raise GovernorError('Explicit non-dispatching simulation acknowledgement required')
            if simulation_policy.activity != activity:
                raise GovernorError('Tuple stage and policy mismatch')
        ident = 'EU-TUPLE:' + sha256_hex([key.unit_id, key.activity, key.revision])
        if stage_contract_id is not None:
            self.register_governed(ident, scope_node_ids, stage_contract_id=stage_contract_id, activity=activity)
        else:
            self.register(ident, scope_node_ids, simulation_policy)
        self.activities[ident].unit_key = key
        self.unit_activity_index[key] = ident
        if supersedes is not None:
            self.unit_activity_successors[supersedes] = key
        self._emit(ident, 'UNIT_TUPLE_REGISTERED', unit_id=unit_id, activity=activity,
                   unit_revision=unit_revision, supersedes=repr(supersedes))
        if supersedes is not None:
            old_id = self.unit_activity_index[supersedes]
            # A frozen accepted revision remains pinned and usable for old
            # baselines. PROVISIONAL/in-progress output is not immutable.
            if self.activities[old_id].state != 'ACCEPTED':
                self._stale_with_dependents({old_id}, 'UPSTREAM_REVISION_ADVANCED')
            else:
                self._emit(old_id, 'ACCEPTED_REVISION_PRESERVED', new_tuple=ident)
        return self.snapshot(ident)

    def _require_unit(self, key: UnitActivityKey) -> Tuple[str, Activity]:
        if not isinstance(key, UnitActivityKey) or key not in self.unit_activity_index:
            raise GovernorError('Unknown pinned EU activity tuple')
        ident = self.unit_activity_index[key]
        return ident, self.activities[ident]

    def publish_unit_output(self, key: UnitActivityKey, artifact_digest: str) -> Dict[str, Any]:
        """Pin a model output by full content digest; revisions are write-once."""
        ident, act = self._require_unit(key)
        if act.state not in {'PROVISIONAL', 'ACCEPTED'}:
            raise GovernorError('Output publication requires PROVISIONAL or ACCEPTED tuple')
        self._check_required_upstreams(act)
        self._check_leases(act)
        if not isinstance(artifact_digest, str) or not FULL_SHA256.fullmatch(artifact_digest):
            raise GovernorError('Full lowercase sha256 artifact digest required')
        if act.artifact_digest and act.artifact_digest != artifact_digest:
            raise GovernorError('Output changed within pinned activity revision')
        if not act.artifact_digest:
            act.artifact_digest = artifact_digest
            self._emit(ident, 'UNIT_OUTPUT_PINNED', artifact_digest=artifact_digest)
        return self.snapshot(ident)

    def declare_provisional_lease(self, consumer: UnitActivityKey, upstream: UnitActivityKey,
                                  assumption_id: str) -> Dict[str, Any]:
        """Pin an upstream output/assumption; no implicit cross-EU authority."""
        consumer_id, downstream = self._require_unit(consumer)
        upstream_id, supplier = self._require_unit(upstream)
        if consumer == upstream:
            raise GovernorError('Self-dependency lease forbidden')
        if downstream.state not in {'IN_PROGRESS', 'PROVISIONAL'} or not downstream.policy.allow_provisional:
            raise GovernorError('Consumer must be executing under provisional policy')
        if supplier.state not in {'PROVISIONAL', 'ACCEPTED'} or not supplier.artifact_digest:
            raise GovernorError('Upstream must expose a pinned provisional/accepted output')
        if not isinstance(assumption_id, str) or not assumption_id.strip():
            raise GovernorError('Explicit assumption ID required')
        if downstream.artifact_digest:
            raise GovernorError('Cannot change assumptions after consumer output is pinned')
        if any(x.assumption_id == assumption_id for x in downstream.provisional_leases):
            raise GovernorError('Duplicate downstream assumption ID')
        if consumer.unit_id != upstream.unit_id:
            if not any(e.get('kind') == 'DEPENDS_ON' and e.get('src') == consumer.unit_id
                       and e.get('dst') == upstream.unit_id for e in self._sds.get('edges', [])):
                raise GovernorError('Cross-EU lease requires canonical consumer-to-supplier DEPENDS_ON')
        elif consumer.activity == upstream.activity:
            raise GovernorError('Same-EU same-stage lease requires separate revision activity contract')
        # Reject a cycle through existing exact runtime lease pins.
        pending = [upstream_id]
        visited = set()
        while pending:
            cursor = pending.pop()
            if cursor == consumer_id:
                raise GovernorError('Provisional lease cycle')
            if cursor in visited:
                continue
            visited.add(cursor)
            pending.extend(self.unit_activity_index[l.upstream]
                           for l in self.activities[cursor].provisional_leases)
        lease = ProvisionalLease(upstream, supplier.artifact_digest, assumption_id)
        downstream.provisional_leases.append(lease)
        self._emit(consumer_id, 'PROVISIONAL_LEASE_PINNED', upstream=repr(upstream),
                   upstream_artifact_digest=lease.artifact_digest, assumption_id=assumption_id)
        return self.snapshot(consumer_id)

    def _lease_impact(self, roots: set[str]) -> set[str]:
        """Transitive dependent tuples only; independent stages stay untouched."""
        affected = set(roots)
        while True:
            additions = {ident for ident, act in self.activities.items() if ident not in affected
                         and any(self.unit_activity_index[lease.upstream] in affected
                                 for lease in act.provisional_leases)}
            if not additions:
                return affected
            affected.update(additions)

    def _stale_with_dependents(self, roots: set[str], reason: str) -> set[str]:
        affected = self._lease_impact(roots)
        for ident in sorted(affected):
            act = self.activities[ident]
            cause = reason if ident in roots else 'UPSTREAM_LEASE_INVALIDATED'
            if act.state != 'STALE':
                act.state = 'STALE'
                act.blockers = sorted(set(act.blockers + ['RECONCILIATION_REQUIRED']))
                act.stale_reasons = sorted(set(act.stale_reasons + [cause]))
                self._emit(ident, 'UNIT_ACTIVITY_STALE', reason=cause)
        return affected

    def invalidate_unit_activity(self, key: UnitActivityKey, *, reason: str) -> Dict[str, Any]:
        """Explicit source invalidation; never mutate an SDS node or output bytes."""
        ident, _ = self._require_unit(key)
        if not isinstance(reason, str) or not reason.strip():
            raise GovernorError('Recorded invalidation reason required')
        changed = self._stale_with_dependents({ident}, reason)
        return {'stale_activity_ids': sorted(changed), 'dispatch_authorized': False,
                'sds_mutated': False}

    def _check_leases(self, act: Activity, *, require_accepted: bool = False) -> None:
        if not act.unit_key:
            return
        for lease in act.provisional_leases:
            upstream_id, supplier = self._require_unit(lease.upstream)
            if (supplier.state not in {'PROVISIONAL', 'ACCEPTED'}
                    or supplier.artifact_digest != lease.artifact_digest):
                self._stale_with_dependents({upstream_id}, 'UPSTREAM_PIN_INVALID')
                raise GovernorError('Pinned upstream lease invalidated')
            if require_accepted and supplier.state != 'ACCEPTED':
                raise GovernorError('Upstream lease remains provisional; acceptance blocked')

    def _check_required_upstreams(self, act: Activity) -> None:
        """Prevent unleased provisional output on canonical EU dependencies."""
        if not act.unit_key:
            return
        by = {n['id']: n for n in self._sds.get('nodes', [])}
        required = {e['dst'] for e in self._sds.get('edges', [])
                    if e.get('kind') == 'DEPENDS_ON' and e.get('src') == act.unit_key.unit_id
                    and by.get(e.get('dst'), {}).get('kind') == 'ENGINEERING_UNIT'}
        pinned = {lease.upstream.unit_id for lease in act.provisional_leases}
        if not required.issubset(pinned):
            raise GovernorError('Provisional EU output requires pinned leases for upstream EU dependencies: '
                                + ', '.join(sorted(required - pinned)))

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
        self._check_required_upstreams(act)
        self._check_leases(act)
        checked=self._validate_governed_evidence(act,evidence,'exit')
        act.exit_evidence={k:sha256_hex(v) for k,v in checked.items()}
        act.state='UNDER_REVIEW';self._emit(activity_id,'SDS_EXIT_EVIDENCE_SUBMITTED',
                  evidence_digests=act.exit_evidence)
        return self.snapshot(activity_id)

    def accept_governed(self,activity_id:str,review:Dict[str,Any]):
        act=self._get(activity_id)
        if not act.governed_contract or act.state!='UNDER_REVIEW':
            raise GovernorError('SDS-governed acceptance requires UNDER_REVIEW')
        self._check_required_upstreams(act)
        self._check_leases(act, require_accepted=True)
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
        self._check_required_upstreams(act)
        self._check_leases(act)
        act.state='PROVISIONAL'; self._emit(activity_id,'PROVISIONAL_OUTPUT')
        return self.snapshot(activity_id)

    def submit_review(self, activity_id, evidence: Dict[str,str]):
        act=self._get(activity_id)
        if act.governed_contract: raise GovernorError('SDS-governed activity requires submit_review_governed')
        if act.state not in {'IN_PROGRESS','PROVISIONAL'}:
            raise GovernorError('Review submission requires running/provisional activity')
        self._check_required_upstreams(act)
        self._check_leases(act)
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
        self._check_required_upstreams(act)
        self._check_leases(act, require_accepted=True)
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
        roots = set(affected)
        affected = self._stale_with_dependents(roots, 'SDS_DEPENDENCY_CHANGE')
        for ident in sorted(roots):
            self._emit(ident,'CHANGE_HOLD',reason='INCOMPLETE_DEPENDENCY_MAPPING' if not dependency_mapping_complete else 'DEPENDENCY_CHANGE')
        return {'affected_activity_ids':sorted(affected),
                'unaffected_activity_ids':sorted(set(scopes)-affected),
                'lease_propagated_activity_ids':sorted(affected-roots),
                'impact_report':report,
                'change_approved':False,'sds_mutated':False,
                'dispatch_authorized':False}

    def snapshot(self, activity_id):
        act=self._get(activity_id)
        return {'activity_id':act.activity_id,'stage':act.policy.activity,
                'unit_activity': ({'unit_id':act.unit_key.unit_id,'activity':act.unit_key.activity,
                                   'revision':act.unit_key.revision} if act.unit_key else None),
                'artifact_digest':act.artifact_digest or None,
                'provisional_leases': [
                    {'upstream': {'unit_id':l.upstream.unit_id, 'activity':l.upstream.activity,
                                  'revision':l.upstream.revision},
                     'artifact_digest':l.artifact_digest, 'assumption_id':l.assumption_id}
                    for l in act.provisional_leases],
                'stale_reasons': list(act.stale_reasons),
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
