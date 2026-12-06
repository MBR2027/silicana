# SILICANA SEC-002 — Revision 1

Founder decisions CA01–CA12 enacted; consolidated abstract architecture, not implementation authorization.

## Typed contract composition
For compatible interface types, producer guarantee under its assumptions must imply consumer precondition in the bound context. Check units, protocol revision, payload fields, temporal semantics, mode, scope and reference plane. For each assumption, bind a producer guarantee or approved environment contract; unknown or circular unsupported assumptions block. A contradiction fails. For latency budgets, compose only serial stages in same metric and conditions; parallel paths require an explicit max/other qualified rule. For shared bandwidth require compatible load and accounting conditions. No universal addition rule.

Dependency direction is producer field → consumer field; dependency edges are distinct from topology and requirement allocation. Cycles in physical behavior are allowed; evaluation cycles require explicit temporal delay, fixed-point proof or reviewed simultaneous constraint solution; no self-justifying maturity. Containment and allocation lineage cannot recurse indefinitely. Cross-plane edges are versioned references, not shared mutable state.

Applicability uses three-valued logic: TRUE activates, FALSE excludes with reason/evidence, UNKNOWN blocks dependent entry/closure. AND false dominates, OR true dominates, NOT unknown remains unknown; invalid type or contradictory bound values FAIL rather than UNKNOWN. Quantifiers over unknown sets UNKNOWN. Scope inheritance requires explicit rules; child cannot silently weaken parent. Optional becomes required if approved contract selects it. Exclusion must record predicate, context and authority.

Realization paths: NEW requires design and DV; REUSE requires version compatibility and delta verification; CUSTOMER requires handoff and responsibility contract; VENDOR requires rights, versioned views, integration conditions and qualification; FOUNDRY requires authorized PDK/library/macro views and applicable release constraints; EXTERNAL requires deliverable and evidence obligations. Every path still requires integration acceptance. No path implies blanket trust.

## Enacted refinements (controlling)
- **CA01-R01** Every mandatory extension has an exact type/version/digest, typed payload, qualified rule definitions and authority; unsupported mandatory semantics hard-block dependent activities.
- **CA01-R02** Every obligation has exact source, scope, single accountable owner and applicable evidence requirements.
- **CA02-R01** Containment is acyclic; engineering dependency cycles are distinct and allowed. Parent closure requires explicit allocation, composition and residual evidence, never child status rollup.
- **CA03-R01** Evaluate applicability in exact instance/mode/realization context using TRUE/FALSE/UNKNOWN; FALSE requires traceable justification, UNKNOWN blocks dependent closure. Reevaluate on changed supporting fingerprints.
- **CA04-R01** Technology binding requires authorized source revision, digest, units, conditions, scope and current qualification evidence. Unbound or conflicting constraints block or fail as appropriate; no invented numerical substitutes.
- **CA04-R02** Qualification status is a derived projection of current acceptance/disposition, never a writable authoritative flag.
- **CA10-R01** Versioned realization decisions select approved profiles for NEW, REUSE, CUSTOMER, VENDOR, FOUNDRY or EXTERNAL at each scope; composite paths use child scopes. Product guarantees remain unchanged unless authorized change.
- **CA10-R02** Derive obligations from profile, applicability and bindings; require appropriate qualification and integration evidence for every path, including usage rights and delivery constraints. Vendor acceptance does not imply product acceptance. Changes invoke CA09.
- **CA11-R01** Proven contradictions FAIL with qualified reproducible witness and source trace; missing, unsupported or suspected mandatory findings BLOCK. Preserve original claims and record options without automatic normative change.
- **CA11-R02** Check assumptions for satisfiability and unsupported circular reasoning; unresolved mandatory contradictions cannot be waived or provisionally passed. Resolve only through authorized revision and CA09 requalification.
- **CA12-R01** Every mandatory product requirement must be allocated or have an owned residual obligation. Composition requires qualified domain rule, compatible assumptions, explicit discharge and independent integration/system acceptance; budgets are not evidence.
- **CA12-R02** Release requires exact approved snapshot, current applicable acceptance dimensions, composition and residual closure, discharged provisional origins, no unresolved mandatory findings, valid waivers and exact qualified manifest, independently authorized.
- **CA12-R03** Respect contractual delivery boundary; pre-silicon evidence cannot establish actual post-silicon performance or yield. Release-relevant changes invoke CA09.
