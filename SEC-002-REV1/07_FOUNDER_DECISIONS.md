# SILICANA SEC-002 — Revision 1

Founder decisions CA01–CA12 enacted; consolidated abstract architecture, not implementation authorization.

### CA01 — Universal contract

**APPROVED_WITH_REFINEMENT**

Common contract envelope with strictly versioned, typed extensions, explicit semantics, validation rules, and traceable authority. Unsupported mandatory semantics must hard-block affected activities.

AF trace: AF01, AF03, AF05

### CA02 — Hierarchy and composition

**APPROVED_WITH_CLARIFICATION**

Explicit parent-level allocation and composition evidence (no naive child status rollup), strictly separating acyclic structural containment from potentially cyclic cross-domain engineering dependencies.

AF trace: AF01, AF05

### CA03 — Cross-cutting applicability

**APPROVED_WITH_REFINEMENT**

Instance/mode/realization evaluation using three-valued logic (TRUE, FALSE with traceable justification, UNKNOWN blocking closure), with mandatory re-evaluation whenever supporting engineering facts change.

AF trace: AF03

### CA04 — Technology binding

**APPROVED_WITH_REFINEMENT**

Versioned, provenance-backed technology bindings capturing revision, qualification status, operating conditions, units, and scope—strictly prohibiting AI-generated numerical substitutes and escalating conflicts rather than auto-resolving them.

AF trace: AF01, AF03, AF05

### CA05 — Responsibility

**APPROVED_WITH_REFINEMENT**

Single accountable owner per obligation with explicit, scoped, revocable delegation, strict separation between execution, evidence production, acceptance, and release authorities, and hard blocks against agent self-authorization.

AF trace: AF02, AF05

### CA06 — Maturity

**APPROVED_WITH_REFINEMENT**

Scoped maturity states (`INTAKE`, `DEFINED`, `REVIEWED`, `BASELINED`) completely decoupled from execution/verification status, permitting activity-level concurrent execution under explicit recorded assumptions while blocking provisional satisfaction of mandatory safety, legal, or semantic obligations.

AF trace: AF02, AF04

### CA07 — Authorization

**APPROVED_WITH_REFINEMENT**

Atomic lease authorization and output registration governed by scope, dependency sets, TTL, and fencing epochs—requiring dependency-aware invalidation, quarantine of superseded outputs, hard bans on irreversible/release actions under provisional leases, and mandatory provisional provenance tagging on outputs so downstream activities cannot consume them implicitly.

AF trace: AF04, AF05

### CA08 — Evidence/acceptance

**APPROVED_WITH_REFINEMENT**

Append-only, version-bound artifact, evidence, assessment, and acceptance records with strict separation of authority; multi-dimensional acceptance criteria; explicit provenance (blocking authoritative closure on undischarged provisional dependencies); historical preservation with new supersession records when applicability changes; and tightly governed, scope-bound waivers prohibited for legal, non-waivable foundry, or mandatory safety obligations.

AF trace: AF02, AF05

### CA09 — Change impact

**APPROVED_WITH_REFINEMENT**

Semantic field-level change detection across specifications, bindings, methodologies, and artifacts; reviewed read-dependency sets where missing dependencies are treated conservatively; deterministic cycle-safe impact propagation distinguishing graph termination from engineering convergence; atomic coordination with CA07 lease invalidation; explicit authorization before reusing existing evidence under a new revision; and conservative requalification defaults whenever an external library, model, or tool fingerprint changes without certified equivalence.

AF trace: AF01, AF02, AF04

### CA10 — Realization

**APPROVED_WITH_REFINEMENT**

Explicit, versioned realization decisions at the appropriate engineering scope.
Separate normative product requirements from realization-specific engineering methodologies.
Derive obligations from approved realization profiles, technology bindings and applicability conditions.
Permit composite realization strategies within a subsystem.
Require qualification of procured, reused, customer-provided and externally developed IP.
Require applicable integration acceptance regardless of realization path.
Prevent vendor evidence from automatically establishing product-level acceptance.
Include licensing, commercial usage rights and authorized delivery constraints.
Treat realization changes as governed specification changes subject to CA09 requalification.

AF trace: AF03, AF05

### CA11 — Contradictions

**APPROVED_WITH_REFINEMENT**

Distinguish proven contradictions, missing information, unresolved applicability and unsupported semantics.
Require reproducible, source-traceable findings for deterministic FAIL results.
Preserve suspected contradictions for engineering review when qualified evaluation is unavailable.
Block affected mandatory obligations rather than invent values or default to acceptance.
Detect incompatible assumptions, unsatisfiable contracts and unsupported circular reasoning.
Permit AI-generated resolution proposals without granting autonomous normative change authority.
Require authorized resolution through versioned specification changes and CA09 requalification.
Preserve original requirements, contradictory source statements and resolution history.
Prevent waivers or provisional assumptions from silently converting unresolved contradictions into successful closure.

AF trace: AF01, AF03, AF04

### CA12 — End-to-end closure

**APPROVED_WITH_REFINEMENT**

Explicit allocation of every mandatory product requirement to engineering obligations or owned residual obligations.
Qualified, domain-specific composition rules rather than generic child-status aggregation.
Explicit compatibility and discharge of cross-component assumptions.
Independent end-to-end integration and system acceptance.
No product closure while applicable residual obligations remain unresolved.
Distinguish budget allocation from demonstrated engineering performance.
Require all applicable acceptance dimensions, current evidence dispositions and discharged provisional dependencies.
Bind final release authorization to the exact approved specification snapshot and qualified artifact manifest.
Require independent, scope-bound release authority.
Prohibit claims of post-silicon performance or manufacturing qualification based solely on pre-silicon evidence.
Apply CA09 requalification whenever a release-relevant dependency changes.

AF trace: AF01, AF02, AF05
