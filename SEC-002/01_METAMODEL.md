# SILICANA SEC-002 — Revision 0

Research proposal, 2026-12-05. No architectural, engineering or implementation approval.

## Record algebra
`Ref<T>` names exact immutable identity/revision (never latest); event references name immutable IDs. `FieldRef` includes record version, canonical field path and expected type. `SourceRef` includes locator, revision, content digest, access/rights classification and authority; unavailable material is UNBOUND. `TypedValue` carries type, unit, value and reference plane if relevant. `Predicate` is a closed expression tree: literal, field, eq/ne, lt/le/gt/ge, in, and/or/not, implies, bounded forall/exists over explicitly bound finite sets, registered rule invocation. No arbitrary code or natural language predicates may pass a gate. `RuleRef` and `TypeRef` identify versioned, qualified definitions. `Maturity` = INTAKE, DEFINED, REVIEWED, BASELINED, scoped per record; status is a projection of decisions, not an editable approval flag. `UNBOUND` is not null, false, zero or inapplicable. Sets have unique values; maps have unique keys. Units must be dimensionally compatible and reference planes explicit. IDs globally unique within a product namespace; revisions monotonically increase; canonical serialization and signing policy remain founder decisions.

## Invariants
- A records are immutable revisions; only authorized approval of a change proposal creates an effective snapshot. Drafts may coexist; approval is a C record, not a mutable A field. Effective snapshot pointer is an authorized projection, never agent writable.
- B lease/event data cannot confer normative validity. Lease pins a snapshot, exact scope, permitted outputs, dependency fingerprint and fencing epoch. No A mutation or C acceptance right is implied.
- C records are append-only; corrections, stale decisions and revocations append new records. Raw evidence is not acceptance. Acceptance of spec review is not verification closure. Historical validity is not current applicability.
- Role assignment must be scoped and time-valid; independent acceptance requires distinct principals and separation group checks; exceptions require explicit governing authority and cannot waive hard safety/legal constraints.
- All unknown applicability or unsupported rules block the affected gate; a demonstrably false applicability condition excludes only its scoped obligation. Conflicts fail, missing inputs block, successful checks pass without automatically authorizing work.
- Contract assumptions and guarantees must be consistent; require satisfiability evidence where applicable to prevent vacuous closure. Every externally required guarantee is allocated or recorded as an unresolved residual.

## Formal entity schemas
See METAMODEL.json for field grammar. The following is the entity catalogue; these are abstract proposal records, not canonical SDS extensions.
### Scope — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `parent`: `Ref<Scope>|null`
- `kind`: `PRODUCT|SUBSYSTEM|EU|CU|INTERFACE|MODE|PHYSICAL_REGION`
- `domain_ids`: `Set<DomainID>`
- `membership`: `Set<Ref<Scope>>`
- `source_refs`: `Set<SourceRef>`
Trace: AF03, AF05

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
Trace: AF03, AF05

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
Trace: AF01, AF03, AF05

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
Trace: AF01, AF03, AF05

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
Trace: AF01, AF03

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
Trace: AF04, AF05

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
Trace: AF02, AF03, AF04, AF05

### Methodology — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `method`: `TypeRef`
- `tool_qualification`: `Predicate`
- `required_artifact_types`: `Set<TypeRef>`
- `assumptions`: `Set<Predicate>`
Trace: AF02, AF04

### EvidenceRequirement — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `obligation`: `Ref<Obligation>`
- `method`: `Ref<Methodology>`
- `criterion`: `Predicate`
- `required_inputs`: `Set<FieldRef>`
- `required_artifact_types`: `Set<TypeRef>`
- `acceptance_role`: `RoleRef`
- `dimension`: `SPEC_REVIEW|VERIFICATION|PHYSICAL|QUALIFICATION|RELEASE`
Trace: AF02, AF03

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
Trace: AF04, AF05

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
Trace: AF01, AF03, AF04

### Allocation — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `parent`: `Ref<Requirement>`
- `children`: `Set<Ref<Obligation>>`
- `composition`: `ALL|BUDGET|ASSUME_GUARANTEE|CUSTOM_RULE`
- `rule`: `RuleRef`
- `residual`: `Predicate`
- `owner`: `RoleRef`
Trace: AF01, AF05

### Binding — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `scope`: `Ref<Scope>`
- `parameter`: `FieldRef`
- `value`: `TypedValue|UNBOUND`
- `source`: `SourceRef`
- `conditions`: `Predicate`
- `qualification`: `Ref<EvidenceRequirement>|null`
Trace: AF01, AF03, AF05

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
Trace: AF02, AF05

### SpecSnapshot — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `records`: `Set<VersionRef>`
- `digest`: `Digest`
- `parent_snapshot`: `Ref<SpecSnapshot>|null`
- `source_refs`: `Set<SourceRef>`
Trace: AF04, AF05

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
Trace: AF02, AF04, AF05

### ChangeProposal — Plane A
- `id`: `ID`
- `revision`: `PositiveInt`
- `base`: `Ref<SpecSnapshot>`
- `proposed_records`: `Set<VersionRef>`
- `reason`: `Text`
- `affected_fields`: `Set<FieldRef>`
- `proposer`: `PrincipalID`
- `source_refs`: `Set<SourceRef>`
Trace: AF04, AF05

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
Trace: AF04, AF05

### ExecutionEvent — Plane B
- `id`: `ID`
- `lease`: `Ref<Lease>`
- `previous_event`: `ID|null`
- `transition`: `TypeRef`
- `actor`: `PrincipalID`
- `time`: `Instant`
- `reason`: `Text`
- `epoch`: `PositiveInt`
Trace: AF04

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
Trace: AF02, AF04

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
Trace: AF02, AF04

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
Trace: AF02, AF05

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
Trace: AF01, AF02, AF04

### Disposition — Plane C
- `id`: `ID`
- `target`: `VersionRef`
- `new_snapshot`: `Ref<SpecSnapshot>`
- `assessment`: `Ref<ImpactAssessment>`
- `verdict`: `STALE|RETAINED|SUPERSEDED|REVOKED`
- `authority`: `Ref<RoleAssignment>`
- `reason`: `Text`
- `time`: `Instant`
Trace: AF02, AF04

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
Trace: AF02, AF05

