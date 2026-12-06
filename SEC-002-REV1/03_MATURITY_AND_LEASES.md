# SILICANA SEC-002 — Revision 1

Founder decisions CA01–CA12 enacted; consolidated abstract architecture, not implementation authorization.

## Separate state machines
| Plane | From | Event / guard | To |
|---|---|---|---|
| A | INTAKE | source linked, unresolved slots explicit | DEFINED (only scoped predicates sufficiently specified) |
| A | DEFINED | applicable spec obligations resolved, review evidence accepted by spec authority | REVIEWED |
| A | REVIEWED | authorized snapshot publication, no conflicting accepted scope | BASELINED |
| A | any | new change proposal | new revision INTAKE or DEFINED; historical revision unchanged |
| B | BLOCKED | entry predicate PASS, valid scoped grant | AUTHORIZED |
| B | AUTHORIZED | current epoch and unexpired lease, worker starts | IN_PROGRESS |
| B | IN_PROGRESS | permitted provisional output registered | PROVISIONAL |
| B | IN_PROGRESS or PROVISIONAL | submit output, no further writes under lease | UNDER_REVIEW |
| B | UNDER_REVIEW | required independent acceptance records current | ACCEPTED |
| B | any active state | expiration/revocation/affected input revision | STALE |
| B | UNDER_REVIEW | rejected evidence or invalid artifact | BLOCKED (new lease required) |
| B | STALE or BLOCKED | fresh eligibility/grant, new epoch | AUTHORIZED |
| C | absent | register content-addressed artifact/evidence/decision | immutable record |
| C | existing | correction, change impact or revocation | append new record; never overwrite |

Maturity is a scoped projection; an intake requirement can coexist with baselined clock contract. B ACCEPTED is an activity disposition only, never product release. B PROVISIONAL records output eligibility, not normative maturity. A draft can be used only by a lease explicitly permitting that snapshot and assumptions. A provisional lease cannot issue irreversible programming, customer release, foundry dispatch or signoff. Normal leases still cannot exercise separate acceptance authority.

## Authorization predicate
`grant(a,s,c) = role_valid AND scope_contained AND entry_pass AND read_set_complete_for_mode AND no_conflict AND effects_allowed AND resources_available`. Unknown required inputs deny grant; provisional mode may replace specific inputs with explicitly bounded assumptions only if activity policy permits and records impact. Unknown safety/rights/irreversible prerequisites cannot be bypassed. Lease acquisition atomically checks snapshot/epoch, records expiry and declared outputs; renewal requires reevaluation. At output commit compare epoch, lease validity, snapshot and read fingerprints atomically; mismatch quarantines artifact (no accepted output). Parallel writers may create proposals but not conflicting effective revisions; publish via compare-and-swap on parent snapshot. Cancellation cannot undo physical effects; those require separate interlocks and authorized operator. Execution logs must record failure/expiry; no auto-retry authority.

## Entry/exit separation
Entry checks authorize action, exit checks artifact/evidence eligibility. Independent C acceptance establishes scoped closure. Neither exit nor lease expiry changes the normative contract. A activity can be accepted under old snapshot and stale for new one; a new lease never overwrites history. B projection records are not inputs to normative truth except as evidence of execution provenance.

## Enacted refinements (controlling)
- **CA05-R01** Exactly one accountable owner per obligation; contributors may be multiple. Delegation must be scoped, revocable, time-valid and within delegator rights.
- **CA05-R02** Executor cannot grant itself authority; execution, evidence production, independent acceptance and release rights are separately checked; producer cannot accept own evidence.
- **CA06-R01** Maturity is a record/revision/context projection independent of execution and verification; INTAKE→DEFINED→REVIEWED→BASELINED requires scoped specification review and publication authority, not implementation evidence.
- **CA06-R02** Concurrent activity eligibility is local; provisional assumptions explicitly bounded and cannot satisfy mandatory safety, legal or unsupported semantic requirements.
- **CA07-R01** Grant atomically checks authority, entry criteria, reviewed read set, scope, snapshot, TTL and fencing epoch. Output registration atomically rechecks current authority, epoch, dependency fingerprints and effect policy; mismatch quarantines output.
- **CA07-R02** Provisional lease forbids irreversible effects, manufacturing, customer release, signoff and tapeout. Outputs inherit union of upstream provisional origins and local assumptions; consumption requires explicit provisional authorization covering all unresolved origins.
- **CA07-R03** Revocation, expiry, supersession and affected dependencies fence writers; renewal/retry requires fresh authorization. No execution lease confers normative approval or acceptance authority.
