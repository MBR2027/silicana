# SILICANA SEC-002 — Revision 0

Research proposal, 2026-12-05. No architectural, engineering or implementation approval.

## Typed contract composition
For compatible interface types, producer guarantee under its assumptions must imply consumer precondition in the bound context. Check units, protocol revision, payload fields, temporal semantics, mode, scope and reference plane. For each assumption, bind a producer guarantee or approved environment contract; unknown or circular unsupported assumptions block. A contradiction fails. For latency budgets, compose only serial stages in same metric and conditions; parallel paths require an explicit max/other qualified rule. For shared bandwidth require compatible load and accounting conditions. No universal addition rule.

Dependency direction is producer field → consumer field; dependency edges are distinct from topology and requirement allocation. Cycles in physical behavior are allowed; evaluation cycles require explicit temporal delay, fixed-point proof or reviewed simultaneous constraint solution; no self-justifying maturity. Containment and allocation lineage cannot recurse indefinitely. Cross-plane edges are versioned references, not shared mutable state.

Applicability uses three-valued logic: TRUE activates, FALSE excludes with reason/evidence, UNKNOWN blocks dependent entry/closure. AND false dominates, OR true dominates, NOT unknown remains unknown; invalid type or contradictory bound values FAIL rather than UNKNOWN. Quantifiers over unknown sets UNKNOWN. Scope inheritance requires explicit rules; child cannot silently weaken parent. Optional becomes required if approved contract selects it. Exclusion must record predicate, context and authority.

Realization paths: NEW requires design and DV; REUSE requires version compatibility and delta verification; CUSTOMER requires handoff and responsibility contract; VENDOR requires rights, versioned views, integration conditions and qualification; FOUNDRY requires authorized PDK/library/macro views and applicable release constraints; EXTERNAL requires deliverable and evidence obligations. Every path still requires integration acceptance. No path implies blanket trust.

## CA01–CA12 traceability
| ID | Decision area | Constructs | AF trace | Proposed rule |
|---|---|---|---|---|
| CA01 | Universal contract | Contract, Obligation, Requirement, Constraint, Decision | AF01 AF03 AF05 | Contract guarantees are scoped predicates; every obligation has source, owner and acceptance requirement. |
| CA02 | Hierarchy and composition | Scope, Allocation, Contract | AF01 AF05 | Containment is acyclic; composition is explicit allocation, not child status aggregation. |
| CA03 | Cross-cutting applicability | Scope, Obligation, Binding | AF03 | Evaluate on instance/mode/realization context; UNKNOWN blocks only dependent scope. |
| CA04 | Technology binding | Binding, Constraint, Interface | AF01 AF03 AF05 | Bind authorized versioned source and units; no fabricated PDK limits. |
| CA05 | Responsibility | RoleAssignment, Contract, Interface | AF02 AF05 | Producer/consumer contract and accountable owner; authority is separately delegated. |
| CA06 | Maturity | SpecSnapshot, SpecReview, Decision | AF02 AF04 | Maturity scoped to record/revision; no implicit implementation authorization. |
| CA07 | Authorization | ActivityDefinition, Lease, ExecutionEvent | AF04 AF05 | Lease restricted by scope, inputs, time, fencing epoch and effect policy. |
| CA08 | Evidence/acceptance | Artifact, Evidence, Acceptance, ReleaseDecision | AF02 AF05 | Evidence append-only; independent acceptance dimension and authority. |
| CA09 | Change impact | ChangeProposal, Dependency, ImpactAssessment, Disposition | AF01 AF02 AF04 | Field-level propagation and reassessment; preserve old records. |
| CA10 | Realization | Contract, Binding, ActivityDefinition | AF03 AF05 | Different paths carry different obligations; vendor qualification not new RTL development. |
| CA11 | Contradictions | Constraint, Decision, SpecReview | AF01 AF03 AF04 | FAIL for proved contradiction, BLOCKED for unknown; authorized change only. |
| CA12 | End-to-end closure | Allocation, EvidenceRequirement, ReleaseDecision | AF01 AF02 AF05 | Composition checks plus residual closure, not leaf PASS alone. |
