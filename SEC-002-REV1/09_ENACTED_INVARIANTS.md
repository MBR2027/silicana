# SILICANA SEC-002 — Revision 1

Founder decisions CA01–CA12 enacted; consolidated abstract architecture, not implementation authorization.

These rules reconcile enacted refinements and take precedence over any earlier proposal wording. They are audit criteria, not executable checks.

### CA01-R01 — AF01, AF03, AF05
Every mandatory extension has an exact type/version/digest, typed payload, qualified rule definitions and authority; unsupported mandatory semantics hard-block dependent activities.

### CA01-R02 — AF01, AF03, AF05
Every obligation has exact source, scope, single accountable owner and applicable evidence requirements.

### CA02-R01 — AF01, AF05
Containment is acyclic; engineering dependency cycles are distinct and allowed. Parent closure requires explicit allocation, composition and residual evidence, never child status rollup.

### CA03-R01 — AF03
Evaluate applicability in exact instance/mode/realization context using TRUE/FALSE/UNKNOWN; FALSE requires traceable justification, UNKNOWN blocks dependent closure. Reevaluate on changed supporting fingerprints.

### CA04-R01 — AF01, AF03, AF05
Technology binding requires authorized source revision, digest, units, conditions, scope and current qualification evidence. Unbound or conflicting constraints block or fail as appropriate; no invented numerical substitutes.

### CA04-R02 — AF01, AF03, AF05
Qualification status is a derived projection of current acceptance/disposition, never a writable authoritative flag.

### CA05-R01 — AF02, AF05
Exactly one accountable owner per obligation; contributors may be multiple. Delegation must be scoped, revocable, time-valid and within delegator rights.

### CA05-R02 — AF02, AF05
Executor cannot grant itself authority; execution, evidence production, independent acceptance and release rights are separately checked; producer cannot accept own evidence.

### CA06-R01 — AF02, AF04
Maturity is a record/revision/context projection independent of execution and verification; INTAKE→DEFINED→REVIEWED→BASELINED requires scoped specification review and publication authority, not implementation evidence.

### CA06-R02 — AF02, AF04
Concurrent activity eligibility is local; provisional assumptions explicitly bounded and cannot satisfy mandatory safety, legal or unsupported semantic requirements.

### CA07-R01 — AF04, AF05
Grant atomically checks authority, entry criteria, reviewed read set, scope, snapshot, TTL and fencing epoch. Output registration atomically rechecks current authority, epoch, dependency fingerprints and effect policy; mismatch quarantines output.

### CA07-R02 — AF04, AF05
Provisional lease forbids irreversible effects, manufacturing, customer release, signoff and tapeout. Outputs inherit union of upstream provisional origins and local assumptions; consumption requires explicit provisional authorization covering all unresolved origins.

### CA07-R03 — AF04, AF05
Revocation, expiry, supersession and affected dependencies fence writers; renewal/retry requires fresh authorization. No execution lease confers normative approval or acceptance authority.

### CA08-R01 — AF02, AF05
Artifacts, evidence, assessments, acceptance and release decisions are append-only, version/context bound; digest proves identity not correctness. Missing/inaccessible/inconclusive evidence cannot close an obligation.

### CA08-R02 — AF02, AF05
Acceptance requires current applicable criterion and independent authority in each required dimension; provisional origins must be discharged by explicit evidence-backed dispositions before authoritative closure.

### CA08-R03 — AF02, AF05
Corrections, revocations and changed applicability append records. Waivers require scoped authorized decision, risk, validity, rationale and affected obligations; prohibited for legal, non-waivable foundry and mandatory safety obligations; waiver is not PASS.

### CA09-R01 — AF01, AF02, AF04
Compare semantic fields, applicability, bindings, methods and artifact fingerprints; use reviewed read sets, including transitive/provisional inputs. Missing dependency information yields UNKNOWN, not independence.

### CA09-R02 — AF01, AF02, AF04
Propagate affected contexts through dependency graph to finite fixed point; record witness paths; engineering convergence is separate and unresolved tradeoffs escalate.

### CA09-R03 — AF01, AF02, AF04
Publish change and invalidate affected or uncertain leases atomically with output registration fencing. Unaffected pinned work may finish but does not imply new-revision acceptance.

### CA09-R04 — AF01, AF02, AF04
Classify UNAFFECTED, REASSESS_REQUIRED, REEXECUTION_REQUIRED or UNKNOWN; retain historical records; evidence reuse under new revision requires explicit authorized assessment. Changed external tool/library/model digest defaults to requalification unless certified equivalent for scope/context.

### CA10-R01 — AF03, AF05
Versioned realization decisions select approved profiles for NEW, REUSE, CUSTOMER, VENDOR, FOUNDRY or EXTERNAL at each scope; composite paths use child scopes. Product guarantees remain unchanged unless authorized change.

### CA10-R02 — AF03, AF05
Derive obligations from profile, applicability and bindings; require appropriate qualification and integration evidence for every path, including usage rights and delivery constraints. Vendor acceptance does not imply product acceptance. Changes invoke CA09.

### CA11-R01 — AF01, AF03, AF04
Proven contradictions FAIL with qualified reproducible witness and source trace; missing, unsupported or suspected mandatory findings BLOCK. Preserve original claims and record options without automatic normative change.

### CA11-R02 — AF01, AF03, AF04
Check assumptions for satisfiability and unsupported circular reasoning; unresolved mandatory contradictions cannot be waived or provisionally passed. Resolve only through authorized revision and CA09 requalification.

### CA12-R01 — AF01, AF02, AF05
Every mandatory product requirement must be allocated or have an owned residual obligation. Composition requires qualified domain rule, compatible assumptions, explicit discharge and independent integration/system acceptance; budgets are not evidence.

### CA12-R02 — AF01, AF02, AF05
Release requires exact approved snapshot, current applicable acceptance dimensions, composition and residual closure, discharged provisional origins, no unresolved mandatory findings, valid waivers and exact qualified manifest, independently authorized.

### CA12-R03 — AF01, AF02, AF05
Respect contractual delivery boundary; pre-silicon evidence cannot establish actual post-silicon performance or yield. Release-relevant changes invoke CA09.
