# SILICANA SEC-002 — Revision 0

Research proposal, 2026-12-05. No architectural, engineering or implementation approval.

## Proposed deterministic impact procedure (not implemented)
1. Compare authorized snapshots and enumerate changed semantic fields, including source revision, applicability, scope membership, role rights and method changes. A missing change classification is UNKNOWN.
2. Traverse directed dependencies from changed fields. Evaluate edge applicability in both contexts; unknown is potentially affected. Track visited (field, revision, context) and explain every path. Cycles require fixed-point impact closure, not recursive infinite traversal.
3. Mark active leases with affected/uncertain read sets stale and fence their output commits. Unaffected leases may finish against pinned snapshots; eligibility for new snapshot is a separate assessment.
4. Reevaluate impacted predicates and allocation residuals. Mark affected evidence/acceptance stale for the new snapshot via append-only disposition. Unknown dependencies conservatively block affected release; do not assert retained merely because no explicit edge exists.
5. Retain evidence only when semantic inputs, applicability, method, environment and authority requirements are equivalent and coverage of dependencies is established; record authorized impact rationale. Rebind acceptance to new snapshot using explicit disposition, never edit old record.
6. Reauthorize only affected activities with fresh lease and required inputs. Publish new snapshot independently of execution completion, subject to spec review requirements. Preserve all historical artifacts and decisions.

Example: changing a power operating point changes PDK/library eligibility, clock mode assumptions, UPF/SDC and analysis inputs. A protocol proof with documented independent inputs may be retained; otherwise mark uncertain. This is selective requalification, not selective optimism.

## Counterexamples
- Missing dependency edge is not evidence of independence: require a complete declared read set and scoped dependency review.
- A revised vendor model with same filename but different digest invalidates affected analysis.
- A change to role delegation does not alter historical evidence, but may prevent future acceptance.
- Simultaneous change and output commit requires atomic epoch validation; timestamp comparison alone is insufficient.

