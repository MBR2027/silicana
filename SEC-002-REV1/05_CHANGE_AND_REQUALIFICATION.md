# SILICANA SEC-002 — Revision 1

Founder decisions CA01–CA12 enacted; consolidated abstract architecture, not implementation authorization.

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

## Enacted refinements (controlling)
- **CA07-R01** Grant atomically checks authority, entry criteria, reviewed read set, scope, snapshot, TTL and fencing epoch. Output registration atomically rechecks current authority, epoch, dependency fingerprints and effect policy; mismatch quarantines output.
- **CA07-R02** Provisional lease forbids irreversible effects, manufacturing, customer release, signoff and tapeout. Outputs inherit union of upstream provisional origins and local assumptions; consumption requires explicit provisional authorization covering all unresolved origins.
- **CA07-R03** Revocation, expiry, supersession and affected dependencies fence writers; renewal/retry requires fresh authorization. No execution lease confers normative approval or acceptance authority.
- **CA09-R01** Compare semantic fields, applicability, bindings, methods and artifact fingerprints; use reviewed read sets, including transitive/provisional inputs. Missing dependency information yields UNKNOWN, not independence.
- **CA09-R02** Propagate affected contexts through dependency graph to finite fixed point; record witness paths; engineering convergence is separate and unresolved tradeoffs escalate.
- **CA09-R03** Publish change and invalidate affected or uncertain leases atomically with output registration fencing. Unaffected pinned work may finish but does not imply new-revision acceptance.
- **CA09-R04** Classify UNAFFECTED, REASSESS_REQUIRED, REEXECUTION_REQUIRED or UNKNOWN; retain historical records; evidence reuse under new revision requires explicit authorized assessment. Changed external tool/library/model digest defaults to requalification unless certified equivalent for scope/context.
