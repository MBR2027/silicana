# SILICANA — TECH-PLATFORM-001: Executable implementation plan
**Version:** 1.0 · **Date:** 2026-11-14 · **Status:** APPROVED PLAN; no new implementation claimed  
**Founder objective:** Permanent customer-facing SILICANA portal and engineering factory substrate, developed with $0 new recurring cloud + AI-API fees until explicit authorization.  
**References:** `DR-PORTAL-001`, `P0_001_BASELINE_INVENTORY_AND_IMPLEMENTATION_CONTRACT.md`, `SDS_Core`/SLC-002 research checkpoint, `TECH-PLATFORM-001_DECISION_RECORD.md`.

## A. Guardrails
- **Reuse**, do not reinvent: canonical SDS v0.5 graph/schema, `unified_sds.validate`, `engineering_digest`, existing authority checks, G1/G2, SLC-002 write-back rules, and regression baselines. Leave production authority flags false.
- **One vertical slice per gate**: tangible browser → API → existing SDS → persisted *candidate* → readback; once accepted, extend the same application in place.
- **One bounded build + one independent acceptance per gate**. A failure yields prioritized blocking findings and explicit GO / FIX-ONCE / STOP; no self-perpetuating test/patch spiral.
- **No one-shot full SDS→full µArch**; E1 is a parallel bounded progressive-contract experiment. The portal must truthfully surface its current limitations.
- **Research data only at P0**; founder works locally. No customer secrets or external upload until legal/security gates.

## B. Source and repository topology (target, not yet provisioned)
```
silicana/
  README.md / docs/decisions/ / docs/checkpoints/ / docs/architecture/
  sds-core/                 # pinned existing canonical SDS sources, test suite
  services/api/             # FastAPI adapters, policy enforcement, AI gateway
  apps/studio/              # React + TypeScript, browser client
  db/migrations/            # PostgreSQL migrations + least privilege policy
  evidence/                 # reproducible test records and manifests (no secrets)
  scripts/                  # bootstrap, regression, backup, restore, manifest
  infra/local/              # local compose, environment templates (no secrets)
```
**Migration strategy:** make a read-only copy of the SLC-002 source as pinned baseline; preserve its test suite; add adapters in separate folders. Require `SDS_BASELINE_SHA256`/pinned engineering digest verification. Do not pretend that source is already committed to GitHub.

## C. Critical path and exit gates

### G0 / P0-002A — Repository + local reproducible foundation
**Dependency:** TECH-PLATFORM-001 approved, P0-001 inventory complete. **Priority:** immediate.  
**Tasks:**
- Inventory exact SLC-002 source, hash snapshot, preserve manifest and 311/311 previously demonstrated tests; independently reproduce on target work environment.
- Create **private founder-controlled GitHub repo** when founder authentication/access is available (otherwise stage complete local Git repository, log push as BLOCKED; never imply push). Add branch protections when available, `.gitignore`, explicit ownership, dependency license inventory; no keys or customer materials.
- Establish Python environment, Node lockfile and local PostgreSQL (`docker compose` optional). Define migration and backup/restore scripts, reproducible offline startup. Fix FastAPI/React versions in lockfiles only after testing actual compatibility.
- Write invariant adapter tests: canonical SDS source bytes unchanged, parent engineering digest recomputed and matched, no authority escalation.
**Evidence/exit:** clean clone/extract reproduces baseline regression; local database migration + backup/restore succeeds; source and environment digest recorded. **Stop:** if canonical core requires rewrite, reject proposed solution and document minimal adapter incompatibility.

### G1 / P0-002B — Read-only real SDS browser
**Dependency:** G0.  
**Tasks:** FastAPI `GET /api/v1/projects/sw1/sds`, `GET /api/v1/projects/sw1/scopes/{scope_id}`; real SW-1 parent parsed/verified by existing SDS core. React browser reads live API, displays 26-node exploration graph only as actually present, maturity `EXPLORATION`, authority flags false, source/revision/digest, scoped omissions.
**Evidence/exit:** API/HTML independently demonstrates real pinned SW-1 node/edge inventory; altered parent digest fails closed; backend data matches file not embedded mock. Restart still works. **Stop:** no fake graphics or fabricated missing hierarchy.

### G2 / P0-002C — Governed research candidate and persistence
**Dependency:** G1. **This is the primary P0 acceptance milestone.**  
**Tasks:** `POST /api/v1/projects/sw1/proposals`, `GET /api/v1/projects/sw1/proposals/{id}`, `GET /api/v1/projects/sw1/events`; candidate limited to approved research-editable fields with explicit allowlist; require parent pin; clone parent and invoke existing `unified_sds.validate`; never mutate parent. PostgreSQL candidate/event tables use actor, tenant/project/scope, revision/digest, precise diff, validation outcome, evidence hash and time. Server binds localhost in internal mode. Research UI creates proposal and shows status PROPOSED or INVALID, never ACCEPTED by default.
**Evidence/exit:** browser submit → canonical validation → durable stored candidate → server restart → exact readback; rejection for stale pins, forbidden authority mutation, forged accepted status, unknown project/scope, invalid types; inspect parent SHA before and after (identical). Event history truthful. Independent reviewer reproduces on fresh start. **Stop:** client-only scratch state or non-canonical validation fails.

### G3 / P0-003 — E1 research evidence + progressive workflow visibility
**Dependency:** G2 + verified E1 artifact. May not authorize B's research outcomes.  
**Tasks:** import B's read-only research contract/proposal and QA evidence with precise source hashes; show scoped buffering proposal and downstream CSR/status dependency; interactive proposal state and unresolved blockers; support workflow of two **bounded, related elaboration transactions**, not full-chip synthesis. Do **not** simulate actual LLM generation. When no trustworthy generative run exists show `NOT_DEMONSTRATED`.
**Evidence/exit:** UI displays actual E1 hashes, alternatives, dependency and QA outcome, with current unapproved authority; no mutation of canonical SW-1. Progressive reconciliation must be evidenced before claiming convergence.

### G4 / P0-004 — AI provider gateway and zero-cost learning instrumentation
**Dependency:** G2; AI runtime may follow G3.  
**Tasks:** versioned `AIProvider` contract (`generate_structured`, `capabilities`, `model/version`, error/timeout, usage); implement **disabled/replay adapter first** and one local Ollama-compatible adapter only if hardware and test model can run. Cloud adapters are configuration-disabled, no API credentials required. Meter calls/tokens/approx local compute, failure causes; set `PAID_AI_ENABLED=false`, `AI_CLOUD_BUDGET_USD=0`, hard-deny cloud invocation without explicit override under founder approval. Implement evidence event schema with `tenant_id/project_id/scope/sds_pin/agent_version/alternatives/outcome/evidence_hash/learning_permission`. Store **qualified** lessons separately from raw outputs, expose advisory retrieval with provenance.
**Evidence/exit:** unsupported model capability fails explicitly; replay works with no model access; gateway never leaks secrets; paid invocation returns deterministic DENIED; learning event survives restart; qualified-only retrieval does not change SDS authority. A *real local generative run* is a separate evidence gate; if hardware insufficient, mark blocked and retain gateway design.

### G5 / P1–P2 — Private design partner readiness, **not automatically authorized**
**Dependency:** legal/IP counsel and entity decision, prototype acceptance G2–G4, partner consent/legal terms.  
**Tasks:** enforce org membership/project access server-side, session auth, least privilege, per-tenant access tests, backups, rate limits, audit, incident response; choose production backend hosting based on reliability and cost; measure end-to-end latency, uptime and costs; invite very small design partner cohort only after explicit founder release approval. Avoid customer-content training by default.
**Evidence/exit:** independent tenant-isolation/security testing and legal review; customer user journey; controlled budget and data retention; no claims of zero hosting cost.

### G6 / P3 — Subscription commercialization, **future decision gate**
**Dependency:** paying design-partner demand, legal/entity/tax readiness, G5.  
**Tasks:** price test and entitlement policies, payment provider selection, metered usage, cancellation/support, invoice/tax handling, access revocation, per-account AI spending caps. Revisit SaaS vs design-program bundled access with evidence.
**Evidence/exit:** actual paid pilot commitment and billing/compliance test; founder approval required before charging a customer.

## D. Execution board (work items with objective, output, acceptance)
| ID | Task | Deliverable | Acceptance | Priority | Owner | Status |
|---|---|---|---|---|---|---|
| G0-01 | Source pin and regression | canonical source inventory, baseline log | hashes verified + baseline tests reproduced | P0 | SILICANA engineering | NEXT |
| G0-02 | Private repo/bootstrap | versioned source, lockfiles, no secrets | clean fresh setup; remote push separately verified | P0 | SILICANA engineering | TODO |
| G0-03 | PostgreSQL schema + migrations | project/org/proposal/event schema | migration+restore; owner and event IDs stable | P0 | SILICANA engineering | TODO |
| G1-01 | Real SDS read API | GET SDS and scope | parent digest verified; actual graph | P0 | SILICANA engineering | TODO |
| G1-02 | Read-only React studio | SW-1 hierarchy/authority UI | browser reads API, not embedded sample | P0 | SILICANA engineering | TODO |
| G2-01 | Governed candidate API | POST/GET proposals | canonical validator, original unchanged | P0 | SILICANA engineering | TODO |
| G2-02 | Durable event store | events + stable content hashes | persistence across restart | P0 | SILICANA engineering | TODO |
| G2-03 | Independent browser QA | reproducible e2e logs | all 8 P0-001 acceptance checks | P0 | Independent reviewer | TODO |
| G3-01 | Real E1 import | pinned evidence and view | no fake generated/accepted states | P1 | SILICANA engineering | DEFERRED |
| G4-01 | AI disabled/replay gateway | provider contract, policy tests | $0 cloud hard-deny | P1 | SILICANA engineering | DEFERRED |
| G4-02 | Local model proof + learning event | bounded real run or explicit BLOCKED | provenance + qualified-advisory retrieval | P1 | SILICANA engineering | DEFERRED |
| BUS-01 | Counsel/employment/IP analysis | counsel clearance and assignments | documented action decision | BLOCKER FOR EXTERNAL | Founder/counsel | OPEN |
| BUS-02 | Entity and commercial route | entity choice, ownership, terms | founder approval + advice | BLOCKER FOR PAID | Founder/counsel/CPA | OPEN |

## E. Gates that are **not** the same
1. **Software integrity**: tests and archive hashes pass.
2. **Engineering authority**: SDS canonical validation and authorized decisions/reviews, independently established.
3. **AI competence**: an agent produces genuine design elaboration and is independently compared against a frozen engineering contract.
4. **Commercial validation**: external customer value/willingness to pay, permitted and measured.
5. **Learning improvement**: held-out engineering outcomes improve vs a pinned no-memory baseline.
Do not promote a PASS from one layer into another.

## F. Minimal security, provenance, cost and learning test matrix
| ID | Test | Required result |
|---|---|---|
| T01 | Canonical parent digest tamper | reject read/edit |
| T02 | SDS authority flag edit | reject; parent bytes unchanged |
| T03 | Stale proposal base digest | reject |
| T04 | POST request setting `ACCEPTED` | reject |
| T05 | Invalid scope or project | reject |
| T06 | Server restart and candidate lookup | byte/hash-equivalent record |
| T07 | Event replay/audit trace | all required provenance linked |
| T08 | No inference runtime / no AI keys | app works; AI DISABLED |
| T09 | Paid AI invocation under P0 | deny before network request |
| T10 | Data export + restore | stable records without cloud dependency |
| T11 | Cross-tenant access (pre-private beta) | deny all unauthorized objects |
| T12 | Learning retrieval | only qualified/allowed lesson, advisory only |
| T13 | Local model missing capabilities | explicit unsupported/blocked, no invented completion |
| T14 | Run-on-clean-machine | docs, lockfiles, migrations and tests reproducible |

## G. Cost control
**P0 budget policy:** $0 new recurring cloud/paid-model charges; use existing machine, private GitHub free tier within limits, local PostgreSQL, Netlify free plan if feasible for *static marketing site only*, and locally disabled/replay AI. Network/utility/hardware/domain/legal costs may exist. Never enter payment credentials or enable auto-recharge in test deployments. Track provider invoices/usage independently of local estimator. If external deployment requires hosted API/DB, stop for cost and security approval instead of choosing a fragile free provider silently.

## H. Founder decision checkpoints
- **After G0:** approve source provenance/repo boundary; choose source account/organization, do not disclose credentials.
- **After G2:** decide GO/REPAIR ONCE/STOP on genuine durable browser journey; only then authorize expansion to G3/G4.
- **Before G5:** independently review employment IP and security/privacy obligations; decide whether/when to incorporate and invite partners.
- **Before G6:** approve prices, plans, billing and nonzero cost limits.

## I. Restart/continuity protocol
At every session end append: date, last accepted gate, commit or source SHA, tests with command and results, source/archive paths, cost exposure, explicit approvals vs blocked items, and **one executable next task**. Do not overwrite checkpoints or spin another plan as a substitute for coding.
