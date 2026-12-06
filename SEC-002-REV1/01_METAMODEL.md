# SILICANA SEC-002 — Revision 1

Founder decisions CA01–CA12 enacted; consolidated abstract architecture, not implementation authorization.

## Record algebra
`Ref<T>` names exact immutable identity/revision (never latest); event references name immutable IDs. `FieldRef` includes record version, canonical field path and expected type. `SourceRef` includes locator, revision, content digest, access/rights classification and authority; unavailable material is UNBOUND. `TypedValue` carries type, unit, value and reference plane if relevant. `Predicate` is a closed expression tree: literal, field, eq/ne, lt/le/gt/ge, in, and/or/not, implies, bounded forall/exists over explicitly bound finite sets, registered rule invocation. No arbitrary code or natural language predicates may pass a gate. `RuleRef` and `TypeRef` identify versioned, qualified definitions. `Maturity` = INTAKE, DEFINED, REVIEWED, BASELINED, scoped per record; status is a projection of decisions, not an editable approval flag. `UNBOUND` is not null, false, zero or inapplicable. Sets have unique values; maps have unique keys. Units must be dimensionally compatible and reference planes explicit. IDs globally unique within a product namespace; revisions monotonically increase; canonical serialization and signing policy remain founder decisions.

## Invariants
- A records are immutable revisions; only authorized approval of a change proposal creates an effective snapshot. Drafts may coexist; approval is a C record, not a mutable A field. Effective snapshot pointer is an authorized projection, never agent writable.
- B lease/event data cannot confer normative validity. Lease pins a snapshot, exact scope, permitted outputs, dependency fingerprint and fencing epoch. No A mutation or C acceptance right is implied.
- C records are append-only; corrections, stale decisions and revocations append new records. Raw evidence is not acceptance. Acceptance of spec review is not verification closure. Historical validity is not current applicability.
- Role assignment must be scoped and time-valid; independent acceptance requires distinct principals and separation group checks; exceptions require explicit governing authority and cannot waive hard safety/legal constraints.
- All unknown applicability or unsupported rules block the affected gate; a demonstrably false applicability condition excludes only its scoped obligation. Conflicts fail, missing inputs block, successful checks pass without automatically authorizing work.
- Contract assumptions and guarantees must be consistent; require satisfiability evidence where applicable to prevent vacuous closure. Every externally required guarantee is allocated or recorded as an unresolved residual.


## Consolidated catalogue
METAMODEL.json is the authoritative abstract field grammar. 09_ENACTED_INVARIANTS.md supplies the enacted guard semantics. All fields required unless explicitly nullable or UNBOUND; no executable schema claim.
### Scope — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `parent`: `Ref<Scope>|null`
- `kind`: `PRODUCT|SUBSYSTEM|EU|CU|INTERFACE|MODE|PHYSICAL_REGION`
- `domain_ids`: `Set<DomainID>`
- `membership`: `Set<Ref<Scope>>`
- `source_refs`: `Set<SourceRef>`
### Requirement — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `source`: `SourceRef`
- `predicate`: `Predicate`
- `applicability`: `Predicate`
- `owner`: `RoleRef`
- `priority`: `MANDATORY|CONDITIONAL|OPTIONAL`
- `acceptance_method`: `Ref<Methodology>|null`
### Contract — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `parties`: `Set<RoleRef>`
- `requirements`: `Set<Ref<Requirement>>`
- `assumptions`: `Set<Predicate>`
- `guarantees`: `Set<Predicate>`
- `ports`: `Set<Ref<Interface>>`
- `obligations`: `Set<Ref<Obligation>>`
- `realization`: `NEW|REUSE|CUSTOMER|VENDOR|FOUNDRY|EXTERNAL`
- `source_refs`: `Set<SourceRef>`
- `extensions`: `Set<TypedExtension>`
- `realization_decision`: `Ref<Decision>`
- `realization_profile`: `TypeRef`
- `context`: `ContextRef`
### Interface — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `producer`: `Ref<Contract>`
- `consumer`: `Ref<Contract>`
- `payload_schema`: `TypeRef`
- `units`: `UnitMap`
- `precondition`: `Predicate`
- `guarantee`: `Predicate`
- `protocol`: `TypeRef|null`
- `scope`: `Ref<Scope>`
- `applicability`: `Predicate`
- `source_refs`: `Set<SourceRef>`
- `temporal_semantics`: `RuleRef`
- `reference_plane`: `ID|null`
- `context`: `ContextRef`
### Constraint — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `predicate`: `Predicate`
- `inputs`: `Set<FieldRef>`
- `derivation`: `RuleRef|null`
- `source_refs`: `Set<SourceRef>`
- `owner`: `RoleRef`
- `applicability`: `Predicate`
### Decision — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `alternatives`: `Set<ID>`
- `selected`: `ID|null`
- `rationale`: `Text`
- `source_refs`: `Set<SourceRef>`
- `authority`: `RoleRef`
- `affected_fields`: `Set<FieldRef>`
- `waiver_terms`: `WaiverTerms|null`
### Obligation — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `contract`: `Ref<Contract>`
- `predicate`: `Predicate`
- `applicability`: `Predicate`
- `required_maturity`: `Maturity`
- `responsible`: `RoleRef`
- `acceptor`: `RoleRef`
- `evidence_requirements`: `Set<Ref<EvidenceRequirement>>`
- `activity_refs`: `Set<Ref<ActivityDefinition>>`
- `source_refs`: `Set<SourceRef>`
- `scope`: `Ref<Scope>`
- `priority`: `MANDATORY|CONDITIONAL|OPTIONAL`
- `waivability`: `WAIVABLE|LEGAL|FOUNDRY_NONWAIVABLE|MANDATORY_SAFETY`
- `contributors`: `Set<RoleRef>`
### Methodology — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `method`: `TypeRef`
- `tool_qualification`: `Predicate`
- `required_artifact_types`: `Set<TypeRef>`
- `assumptions`: `Set<Predicate>`
### EvidenceRequirement — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `obligation`: `Ref<Obligation>`
- `method`: `Ref<Methodology>`
- `criterion`: `Predicate`
- `required_inputs`: `Set<FieldRef>`
- `required_artifact_types`: `Set<TypeRef>`
- `acceptance_role`: `RoleRef`
- `dimension`: `TypeRef`
- `context`: `ContextRef`
### ActivityDefinition — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `kind`: `TypeRef`
- `entry`: `Predicate`
- `exit`: `Predicate`
- `read_set`: `Set<FieldRef>`
- `permitted_output_types`: `Set<TypeRef>`
- `provisional_allowed`: `Bool`
- `prohibited_effects`: `Set<TypeRef>`
- `required_authority`: `RoleRef`
- `dependency_review_required`: `Bool`
- `allowed_assumption_fields`: `Set<FieldRef>`
- `allowed_effects`: `Set<TypeRef>`
### Dependency — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `producer`: `FieldRef`
- `consumer`: `FieldRef`
- `kind`: `VALUE|ASSUMPTION|INTERFACE|ALLOCATION|EVIDENCE_INPUT`
- `condition`: `Predicate`
- `required_maturity`: `Maturity`
- `invalidation`: `RuleRef`
- `owner`: `RoleRef`
- `context`: `ContextRef`
- `read_set_review`: `Ref<SpecReview>|null`
### Allocation — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `parent`: `Ref<Requirement>`
- `children`: `Set<Ref<Obligation>>`
- `composition`: `ALL|BUDGET|ASSUME_GUARANTEE|CUSTOM_RULE`
- `rule`: `RuleRef`
- `residual`: `Predicate`
- `owner`: `RoleRef`
- `residual_obligations`: `Set<Ref<Obligation>>`
- `composition_evidence`: `Set<Ref<EvidenceRequirement>>`
- `assumption_discharge`: `Set<Ref<Obligation>>`
### Binding — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `parameter`: `FieldRef`
- `value`: `TypedValue|UNBOUND`
- `source`: `SourceRef`
- `conditions`: `Predicate`
- `qualification`: `Ref<EvidenceRequirement>|null`
- `unit`: `UnitRef|null`
- `source_revision`: `ID`
- `qualification_acceptance`: `Ref<Acceptance>|null`
- `qualification_status`: `UNBOUND|UNQUALIFIED|QUALIFIED|STALE`
- `context`: `ContextRef`
### RoleAssignment — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `role`: `RoleRef`
- `principal`: `PrincipalID`
- `scope`: `Ref<Scope>`
- `rights`: `Set<Right>`
- `delegation_source`: `SourceRef`
- `valid_interval`: `Interval`
- `separation_group`: `ID`
- `delegator`: `Ref<RoleAssignment>|null`
- `revocable`: `Bool`
### SpecSnapshot — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `records`: `Set<VersionRef>`
- `digest`: `Digest`
- `parent_snapshot`: `Ref<SpecSnapshot>|null`
- `source_refs`: `Set<SourceRef>`
### SpecReview — Plane C
- `id`: `ID`
- `snapshot`: `Ref<SpecSnapshot>`
- `scope`: `Ref<Scope>`
- `covered_records`: `Set<VersionRef>`
- `verdict`: `ACCEPT|REJECT`
- `evidence`: `Set<Ref<Evidence>>`
- `authority`: `Ref<RoleAssignment>`
- `signature`: `Signature`
- `time`: `Instant`
- `context`: `ContextRef`
- `purpose`: `DEFINITION|READ_SET|BASELINE`
### ChangeProposal — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `base`: `Ref<SpecSnapshot>`
- `proposed_records`: `Set<VersionRef>`
- `reason`: `Text`
- `affected_fields`: `Set<FieldRef>`
- `proposer`: `PrincipalID`
- `source_refs`: `Set<SourceRef>`
### Lease — Plane B
- `id`: `ID`
- `activity`: `Ref<ActivityDefinition>`
- `snapshot`: `Ref<SpecSnapshot>`
- `scope`: `Ref<Scope>`
- `executor`: `PrincipalID`
- `authority`: `Ref<RoleAssignment>`
- `read_fingerprints`: `Map<FieldRef,Digest>`
- `assumptions`: `Set<Predicate>`
- `output_types`: `Set<TypeRef>`
- `mode`: `NORMAL|PROVISIONAL`
- `epoch`: `PositiveInt`
- `expires`: `Instant`
- `prohibited_effects`: `Set<TypeRef>`
- `issued`: `Instant`
- `ttl`: `Duration`
- `dependency_review`: `Ref<SpecReview>`
- `allowed_effects`: `Set<TypeRef>`
- `provisional_inputs`: `Set<Ref<Artifact>>`
- `assumption_ids`: `Set<ID>`
- `assumption_records`: `Set<ProvisionalAssumption>`
### ExecutionEvent — Plane B
- `id`: `ID`
- `lease`: `Ref<Lease>`
- `previous_event`: `ID|null`
- `transition`: `GRANT|START|REGISTER_PROVISIONAL|SUBMIT|ACCEPT|REJECT|EXPIRE|REVOKE|INVALIDATE|QUARANTINE`
- `actor`: `PrincipalID`
- `time`: `Instant`
- `reason`: `Text`
- `epoch`: `PositiveInt`
- `registered_artifacts`: `Set<Ref<Artifact>>`
- `outcome`: `RECORDED|QUARANTINED|DENIED`
### Artifact — Plane C
- `id`: `ID`
- `digest`: `Digest`
- `type`: `TypeRef`
- `lease`: `Ref<Lease>`
- `snapshot`: `Ref<SpecSnapshot>`
- `input_fingerprints`: `Map<FieldRef,Digest>`
- `location`: `URI`
- `producer`: `PrincipalID`
- `provisional`: `Bool`
- `parents`: `Set<Ref<Artifact>>`
- `provisional_origins`: `Set<ID>`
- `registration`: `Ref<ExecutionEvent>`
- `context`: `ContextRef`
### Evidence — Plane C
- `id`: `ID`
- `artifact_refs`: `Set<Ref<Artifact>>`
- `requirement`: `Ref<EvidenceRequirement>`
- `snapshot`: `Ref<SpecSnapshot>`
- `scope`: `Ref<Scope>`
- `input_fingerprints`: `Map<FieldRef,Digest>`
- `method`: `Ref<Methodology>`
- `result`: `PASS|FAIL|INCONCLUSIVE`
- `observed`: `TypedValue`
- `environment`: `Digest`
- `producer`: `PrincipalID`
- `time`: `Instant`
- `lease`: `Ref<Lease>`
- `provisional_origins`: `Set<ID>`
- `tool_model_library_digests`: `Map<ID,Digest>`
- `context`: `ContextRef`
- `limitations`: `Set<Text>`
### Acceptance — Plane C
- `id`: `ID`
- `evidence`: `Set<Ref<Evidence>>`
- `requirement`: `Ref<EvidenceRequirement>`
- `snapshot`: `Ref<SpecSnapshot>`
- `scope`: `Ref<Scope>`
- `verdict`: `ACCEPT|REJECT|WAIVE`
- `authority`: `Ref<RoleAssignment>`
- `rationale`: `Text`
- `exception`: `Ref<Decision>|null`
- `signature`: `Signature`
- `time`: `Instant`
- `assessments`: `Set<Ref<Assessment>>`
- `discharges`: `Set<Ref<Disposition>>`
- `context`: `ContextRef`
- `waiver`: `Ref<Decision>|null`
### ImpactAssessment — Plane C
- `id`: `ID`
- `old_snapshot`: `Ref<SpecSnapshot>`
- `new_snapshot`: `Ref<SpecSnapshot>`
- `changed_fields`: `Set<FieldRef>`
- `affected`: `Set<VersionRef>`
- `retained`: `Set<VersionRef>`
- `uncertain`: `Set<VersionRef>`
- `reasons`: `Map<VersionRef,Text>`
- `authority`: `Ref<RoleAssignment>`
- `time`: `Instant`
- `paths`: `Set<ImpactPath>`
- `dependency_reviews`: `Set<Ref<SpecReview>>`
- `outcomes`: `Map<VersionRef,ImpactOutcome>`
### Disposition — Plane C
- `id`: `ID`
- `target`: `VersionRef`
- `new_snapshot`: `Ref<SpecSnapshot>`
- `assessment`: `Ref<ImpactAssessment>`
- `verdict`: `STALE|RETAINED|SUPERSEDED|REVOKED|REASSESS_REQUIRED|REEXECUTION_REQUIRED|UNKNOWN|ASSUMPTION_DISCHARGED`
- `authority`: `Ref<RoleAssignment>`
- `reason`: `Text`
- `time`: `Instant`
- `support`: `Set<VersionRef>`
- `context`: `ContextRef`
- `assumption_ids`: `Set<ID>`
### ReleaseDecision — Plane C
- `id`: `ID`
- `snapshot`: `Ref<SpecSnapshot>`
- `scope`: `Ref<Scope>`
- `accepted_obligations`: `Set<Ref<Acceptance>>`
- `spec_reviews`: `Set<Ref<SpecReview>>`
- `authority`: `Ref<RoleAssignment>`
- `verdict`: `ACCEPT|REJECT`
- `manifest`: `Digest`
- `signature`: `Signature`
- `time`: `Instant`
- `artifact_refs`: `Set<Ref<Artifact>>`
- `residual_acceptances`: `Set<Ref<Acceptance>>`
- `composition_acceptances`: `Set<Ref<Acceptance>>`
- `delivery_boundary`: `TypeRef`
### Assessment — Plane C
- `id`: `ID`
- `snapshot`: `Ref<SpecSnapshot>`
- `scope`: `Ref<Scope>`
- `context`: `ContextRef`
- `criterion`: `Ref<EvidenceRequirement>`
- `evidence`: `Set<Ref<Evidence>>`
- `rule`: `RuleRef`
- `result`: `PASS|FAIL|INCONCLUSIVE|BLOCKED`
- `assessor`: `PrincipalID`
- `authority`: `Ref<RoleAssignment>`
- `rationale`: `Text`
- `time`: `Instant`
### ApplicabilityAssessment — Plane C
- `id`: `ID`
- `snapshot`: `Ref<SpecSnapshot>`
- `obligation`: `Ref<Obligation>`
- `context`: `ContextRef`
- `predicate`: `Predicate`
- `inputs`: `Map<FieldRef,Digest>`
- `result`: `TRUE|FALSE|UNKNOWN`
- `justification`: `Text`
- `authority`: `Ref<RoleAssignment>`
- `time`: `Instant`
### EquivalenceAssessment — Plane C
- `id`: `ID`
- `old_digest`: `Digest`
- `new_digest`: `Digest`
- `scope`: `Ref<Scope>`
- `context`: `ContextRef`
- `criteria`: `Set<Ref<EvidenceRequirement>>`
- `evidence`: `Set<Ref<Evidence>>`
- `verdict`: `CERTIFIED_EQUIVALENT|NOT_EQUIVALENT|UNKNOWN`
- `authority`: `Ref<RoleAssignment>`
- `time`: `Instant`
### Finding — Plane C
- `id`: `ID`
- `snapshot`: `Ref<SpecSnapshot>`
- `scope`: `Ref<Scope>`
- `context`: `ContextRef`
- `fields`: `Set<FieldRef>`
- `sources`: `Set<SourceRef>`
- `rule`: `RuleRef|null`
- `kind`: `PROVEN_CONTRADICTION|SUSPECTED_CONTRADICTION|MISSING|UNSUPPORTED|UNKNOWN_APPLICABILITY|UNSUPPORTED_CYCLE`
- `result`: `FAIL|BLOCKED`
- `witness`: `TypedValue|UNBOUND`
- `resolution`: `Ref<ChangeProposal>|null`
- `time`: `Instant`
