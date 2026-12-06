# SILICANA SEC-002 — Revision 0

Research proposal, 2026-12-05. No architectural, engineering or implementation approval.

All CA01–CA12 remain pending. Approve individually, revise or defer. No decision below is enacted.

### CA01 — Universal contract
Proposal: Contract guarantees are scoped predicates; every obligation has source, owner and acceptance requirement.

Tradeoff: Generic predicate system vs specialized contract families; prefer common envelope with qualified typed extensions.

Status: PENDING_FOUNDER. Trace: AF01 AF03 AF05

### CA02 — Hierarchy and composition
Proposal: Containment is acyclic; composition is explicit allocation, not child status aggregation.

Tradeoff: Explicit allocations cost authoring effort but avoid false hierarchical closure.

Status: PENDING_FOUNDER. Trace: AF01 AF05

### CA03 — Cross-cutting applicability
Proposal: Evaluate on instance/mode/realization context; UNKNOWN blocks only dependent scope.

Tradeoff: Three-valued evaluation blocks ambiguous scope; requires explicit context.

Status: PENDING_FOUNDER. Trace: AF03

### CA04 — Technology binding
Proposal: Bind authorized versioned source and units; no fabricated PDK limits.

Tradeoff: Source binding adds qualification overhead but avoids invented constraints.

Status: PENDING_FOUNDER. Trace: AF01 AF03 AF05

### CA05 — Responsibility
Proposal: Producer/consumer contract and accountable owner; authority is separately delegated.

Tradeoff: Independent roles may slow small teams; separate principals, not necessarily organizations.

Status: PENDING_FOUNDER. Trace: AF02 AF05

### CA06 — Maturity
Proposal: Maturity scoped to record/revision; no implicit implementation authorization.

Tradeoff: Scoped maturity adds bookkeeping but avoids global waterfall.

Status: PENDING_FOUNDER. Trace: AF02 AF04

### CA07 — Authorization
Proposal: Lease restricted by scope, inputs, time, fencing epoch and effect policy.

Tradeoff: Fenced leases require concurrency control; avoid unbounded authorization.

Status: PENDING_FOUNDER. Trace: AF04 AF05

### CA08 — Evidence/acceptance
Proposal: Evidence append-only; independent acceptance dimension and authority.

Tradeoff: Immutable evidence increases storage; enables reproducibility.

Status: PENDING_FOUNDER. Trace: AF02 AF05

### CA09 — Change impact
Proposal: Field-level propagation and reassessment; preserve old records.

Tradeoff: Conservative uncertainty may over-invalidate; require declared read sets.

Status: PENDING_FOUNDER. Trace: AF01 AF02 AF04

### CA10 — Realization
Proposal: Different paths carry different obligations; vendor qualification not new RTL development.

Tradeoff: Realization-specific profiles avoid building procured IP from scratch.

Status: PENDING_FOUNDER. Trace: AF03 AF05

### CA11 — Contradictions
Proposal: FAIL for proved contradiction, BLOCKED for unknown; authorized change only.

Tradeoff: No auto-repair of contradictory customer intent; human resolution required.

Status: PENDING_FOUNDER. Trace: AF01 AF03 AF04

### CA12 — End-to-end closure
Proposal: Composition checks plus residual closure, not leaf PASS alone.

Tradeoff: Composition proofs add cost; essential for emergent end-to-end behavior.

Status: PENDING_FOUNDER. Trace: AF01 AF02 AF05

