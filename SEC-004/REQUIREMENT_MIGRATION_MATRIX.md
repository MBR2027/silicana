# All 27 requirements — implementation planning, not compliance

## CA01-R01 — W02 / EXTEND_AND_GATE
Every mandatory extension has an exact type/version/digest, typed payload, qualified rule definitions and authority; unsupported mandatory semantics hard-block dependent activities.

Audit: PARTIAL. Opt-in semantic rules block unsupported types; profile pins exist, but generic node data is unconstrained.

Migration: Mandatory extension registry, typed payload/version/authority and enforcement on every dependent activity.

Source: src/canonical_semantics.py:278-332; src/golden_readiness.py:45-63; src/unified_sds.schema.json:379-381. Tests: tests/test_canonical_semantics_memory_fabric.py:162-169; tests/test_v10_golden_policy_profile_schema.py:31-61.

AT-CA01-R01: Unregistered mandatory extension; then exact qualified extension with matching digest and valid payload → BLOCKED; then criterion PASS only. Contributors: W01, W04.

## CA01-R02 — W02 / EXTEND
Every obligation has exact source, scope, single accountable owner and applicable evidence requirements.

Audit: PARTIAL. Obligation inventory checks fields, node kind and references; EU ownership is bounded object ownership.

Migration: Per-obligation accountable principal, exact source and criterion linkage.

Source: src/obligation_completeness.py:128-185; src/engineering_units.py:278-300; src/unified_sds.schema.json:365-381. Tests: tests/test_core_purity_obligation_inventory.py:100-159; tests/test_slc003_canonical_units.py:93-112.

AT-CA01-R02: Missing source or owner; two accountable owners; complete obligation → BLOCKED; reject; eligible for scoped review only. Contributors: W01, W04.

## CA02-R01 — W06 / REFINE
Containment is acyclic; engineering dependency cycles are distinct and allowed. Parent closure requires explicit allocation, composition and residual evidence, never child status rollup.

Audit: PARTIAL. Containment cycle rejected separately; EU dependency cycle reported as unresolved integration blocker, not structural ERROR.

Migration: Explicit allocation and residual acceptance; permit governed iterative convergence rather than blanket cycle closure block.

Source: src/unified_sds.py:182-205; src/engineering_units.py:302-377; src/contract_completeness.py:375-427. Tests: tests/test_slc003_canonical_units.py:125-162; tests/test_core_purity_obligation_inventory.py:116-125.

AT-CA02-R01: Containment loop; engineering dependency loop; accepted children without composition → reject containment; allow iterative graph but block unresolved closure; block parent. Contributors: W02, W05.

## CA03-R01 — W02 / EXTEND_AND_GATE
Evaluate applicability in exact instance/mode/realization context using TRUE/FALSE/UNKNOWN; FALSE requires traceable justification, UNKNOWN blocks dependent closure. Reevaluate on changed supporting fingerprints.

Audit: PARTIAL. Scoped exclusions require authority; profile applicability checks are narrow, not a contextual predicate system.

Migration: Three-valued instance/mode/realization evaluation with fact pins and reevaluation; avoid area-wide exclusion from intersecting scope alone.

Source: src/contract_completeness.py:76-119; src/golden_readiness.py:72-98; src/contract_profiles.py:92-103. Tests: tests/test_v10_golden_policy_profile_schema.py:62-81; tests/test_v05_i2_2_contracts.py:172-192.

AT-CA03-R01: Two modes differ; unknown context; change supporting fact → separate TRUE/FALSE with reason; UNKNOWN blocks only dependent scope; recompute. Contributors: W04, W05.

## CA04-R01 — W03 / EXTEND_AND_GATE
Technology binding requires authorized source revision, digest, units, conditions, scope and current qualification evidence. Unbound or conflicting constraints block or fail as appropriate; no invented numerical substitutes.

Audit: PARTIAL. Exact integration pins vendor/version/configuration, rights source and manifest digest; source catalog used in Golden review.

Migration: Authorized technology constraints, units, PVT/mode, qualification evidence and conflict checks across scopes.

Source: src/exact_integration.py:45-94; src/golden_readiness.py:65-70. Tests: tests/test_v05_i2_6_exact_integration.py:43-62; tests/test_v05_i2_7_9_conformance_and_governor.py:23-49.

AT-CA04-R01: Unbound voltage limit; incompatible qualified units/range; valid qualified binding → BLOCKED; FAIL with witness where contradictory; criterion PASS. Contributors: W01, W05.

## CA04-R02 — W03 / REFACTOR
Qualification status is a derived projection of current acceptance/disposition, never a writable authoritative flag.

Audit: PARTIAL. Legacy _ip_qualified accepts BOUND or vendor/version, while strict opt-in integration checks stronger metadata.

Migration: Replace writable binding qualification shortcuts with current acceptance projections; no legacy promotion.

Source: src/contract_completeness.py:128-141; src/exact_integration.py:63-94; src/customer_transactions.py:120-127. Tests: tests/test_v05_i2_2_contracts.py:114-121; tests/test_v05_i2_6_exact_integration.py:51-62.

AT-CA04-R02: BOUND IP with vendor/version but no current acceptance → not qualified; dependent gate BLOCKED. Contributors: W01, W05.

## CA05-R01 — W04 / EXTEND
Exactly one accountable owner per obligation; contributors may be multiple. Delegation must be scoped, revocable, time-valid and within delegator rights.

Audit: PARTIAL. Scoped actor-class grants and exclusive EU object ownership exist.

Migration: Exactly one accountable owner per obligation; delegated rights, scope, revocation and expiration.

Source: src/authority.py:169-250; src/engineering_units.py:373-375. Tests: tests/test_slc003_canonical_units.py:105-112; tests/test_v05_i1_3_adversarial.py:95-127.

AT-CA05-R01: Duplicate owner or expired delegation; valid delegated owner → reject; permit scoped action only. Contributors: W01.

## CA05-R02 — W04 / REFACTOR
Executor cannot grant itself authority; execution, evidence production, independent acceptance and release rights are separately checked; producer cannot accept own evidence.

Audit: PARTIAL. Prototype actor authentication and reviewer-role checks; simulator has external-review confirmation.

Migration: Real principal authentication, delegation and producer/acceptor inequality, separate release rights; caller assertions are not authority.

Source: src/authority.py:71-90; src/governor_g1.py:400-421; src/governor_g1.py:474-486. Tests: tests/test_g11_sds_stage_contracts.py:68-86; tests/test_g1_governor_kernel.py:31-40.

AT-CA05-R02: Executor attempts self-grant or producer self-acceptance; independent role → deny both; independent decision only with valid evidence. Contributors: W01.

## CA06-R01 — W01 / REFACTOR
Maturity is a record/revision/context projection independent of execution and verification; INTAKE→DEFINED→REVIEWED→BASELINED requires scoped specification review and publication authority, not implementation evidence.

Audit: PARTIAL. G06 separates review from verification, but document-wide maturity includes IMPLEMENTATION_READY and RELEASE_CANDIDATE, gate-coupled.

Migration: Scoped normative maturity projection independent of implementation and release.

Source: src/maturity.py:16-75; src/golden_readiness.py:100-135; src/unified_sds.py:103-126. Tests: tests/test_v05_i2_1_schema.py:67-105; tests/test_v10_golden_policy_profile_schema.py:82-99.

AT-CA06-R01: Successful implementation or legacy release label without spec review; authorized scoped review/publication → no maturity promotion; scoped transition only. Contributors: W04.

## CA06-R02 — W01 / EXTEND_AND_GATE
Concurrent activity eligibility is local; provisional assumptions explicitly bounded and cannot satisfy mandatory safety, legal or unsupported semantic requirements.

Audit: PARTIAL. Independent scope grants, overlapping activity tuples and upstream provisional pins exist in non-dispatching simulator.

Migration: Bounded assumption objects with hard exclusions for mandatory safety/legal/unsupported semantics and local eligibility.

Source: src/authority.py:198-227; src/governor_g1.py:156-210; src/governor_g1.py:233-272. Tests: tests/test_slc0032_unit_activity_leases.py:77-86; tests/test_slc0032_unit_activity_leases.py:120-138.

AT-CA06-R02: Unrelated unresolved input; permitted assumption; mandatory safety/legal/unsupported rule → local work may proceed if eligible; tag provisional; deny last case. Contributors: W04.

## CA07-R01 — W04 / REFACTOR
Grant atomically checks authority, entry criteria, reviewed read set, scope, snapshot, TTL and fencing epoch. Output registration atomically rechecks current authority, epoch, dependency fingerprints and effect policy; mismatch quarantines output.

Audit: PARTIAL. Simulator pins snapshot, scope and contract, checks output digest and upstream pins; no transactional execution authority.

Migration: Atomic grant/commit, TTL, epoch, reviewed reads, effects and quarantine; actual concurrent fencing absent.

Source: src/governor_g1.py:47-104; src/governor_g1.py:217-231; src/governor_g1.py:331-345. Tests: tests/test_slc0032_unit_activity_leases.py:139-162; tests/test_g11_sds_stage_contracts.py:65-79.

AT-CA07-R01: Grant then concurrent revision change or TTL expiry before commit; valid current writer → fence and quarantine stale output; register valid output once. Contributors: W01, W05.

## CA07-R02 — W04 / EXTEND_AND_GATE
Provisional lease forbids irreversible effects, manufacturing, customer release, signoff and tapeout. Outputs inherit union of upstream provisional origins and local assumptions; consumption requires explicit provisional authorization covering all unresolved origins.

Audit: PARTIAL. Runtime pins explicit upstream assumption and blocks unleased EU dependency; G1 cannot dispatch at all.

Migration: Transitive provisional origin union on artifacts, explicit authorized consumption, and irreversible effect enforcement in real executor.

Source: src/governor_g1.py:1-9; src/governor_g1.py:233-272; src/governor_g1.py:306-329. Tests: tests/test_slc0032_unit_activity_leases.py:195-208; tests/test_slc0032_unit_activity_leases.py:223-248.

AT-CA07-R02: Two upstream provisional origins and local assumption; implicit downstream consumption or irreversible action → union all origins; deny implicit consumption and irreversible effect. Contributors: W01, W05.

## CA07-R03 — W04 / REFACTOR
Revocation, expiry, supersession and affected dependencies fence writers; renewal/retry requires fresh authorization. No execution lease confers normative approval or acceptance authority.

Audit: PARTIAL. Stale states and successor identity prevent selected simulated reuse; no actual time-limited authorization lease.

Migration: Expiry/revocation/epoch fencing, fresh retry authorization and persistent enforcement.

Source: src/governor_g1.py:285-304; src/governor_g1.py:422-442; src/governor_g1.py:487-518. Tests: tests/test_g1_governor_kernel.py:66-74; tests/test_slc0032_unit_activity_leases.py:249-284.

AT-CA07-R03: Revoked/expired lease or retry without fresh grant → reject authoritative commit; require fresh epoch and authorization. Contributors: W01, W05.

## CA08-R01 — W01 / REFACTOR
Artifacts, evidence, assessments, acceptance and release decisions are append-only, version/context bound; digest proves identity not correctness. Missing/inaccessible/inconclusive evidence cannot close an obligation.

Audit: PARTIAL. Evidence registry ties metadata digest to scope, stage checks evidence types and metrics; same evidence ID replaced in returned SDS.

Migration: Append-only separately stored artifact/evidence/assessment/acceptance records, custody and missing/inconclusive blocking.

Source: src/authority.py:386-450; src/governor_g1.py:346-376; src/unified_sds.schema.json:249-260. Tests: tests/test_v05_i1_3_adversarial.py:42-94; tests/test_g11_sds_stage_contracts.py:60-79.

AT-CA08-R01: Same evidence ID different bytes; inaccessible report; original bytes → reject overwrite and append correction by new ID; block closure; preserve original. Contributors: W04, W05, W06.

## CA08-R02 — W01 / REFACTOR
Acceptance requires current applicable criterion and independent authority in each required dimension; provisional origins must be discharged by explicit evidence-backed dispositions before authoritative closure.

Audit: PARTIAL. G06 separates dimensions; governed reviewer check and upstream accepted-state prerequisite.

Migration: Independent principal per applicable criterion/dimension; explicit evidence-backed discharge of inherited provisional origins.

Source: src/golden_readiness.py:100-135; src/governor_g1.py:306-316; src/governor_g1.py:400-421. Tests: tests/test_v10_golden_policy_profile_schema.py:82-99; tests/test_slc0032_unit_activity_leases.py:195-208.

AT-CA08-R02: Independent acceptance missing in one dimension or origin undischarged → block authoritative closure until both resolved. Contributors: W04, W05, W06.

## CA08-R03 — W01 / REFACTOR
Corrections, revocations and changed applicability append records. Waivers require scoped authorized decision, risk, validity, rationale and affected obligations; prohibited for legal, non-waivable foundry and mandatory safety obligations; waiver is not PASS.

Audit: PARTIAL. Authorized exclusions have scope and justification; evidence registry replaces entries and scope invalidation drops active grants.

Migration: Append-only supersession and scoped risk/validity/authority waiver record with non-waivable classification; exclusion is not waiver.

Source: src/contract_completeness.py:76-119; src/authority.py:348-383; src/authority.py:438-450. Tests: tests/test_v10_golden_policy_profile_schema.py:68-81; tests/test_v05_i2_2_contracts.py:172-192.

AT-CA08-R03: Partial overlap exclusion; waiver on legal/foundry non-waivable/safety; valid scoped waiver → do not suppress outside scope; deny; record deviation not PASS. Contributors: W04, W05, W06.

## CA09-R01 — W05 / EXTEND_AND_GATE
Compare semantic fields, applicability, bindings, methods and artifact fingerprints; use reviewed read sets, including transitive/provisional inputs. Missing dependency information yields UNKNOWN, not independence.

Audit: PARTIAL. Whole node/edge directional fingerprints and before/after projections; unknown edge kinds fail closed.

Migration: Reviewed field-level read sets, completeness, transitive and external dependencies; missing record is UNKNOWN.

Source: src/engineering.py:67-126; src/integration_closure.py:55-93. Tests: tests/test_v05_i2_3_1_dependency_integrity.py:40-74; tests/test_v05_i2_7_9_conformance_and_governor.py:63-78.

AT-CA09-R01: Read set absent; field outside reviewed complete read set; external digest changes → UNKNOWN; eligible for explicit independence assessment; requalify default. Contributors: W01, W04.

## CA09-R02 — W05 / EXTEND
Propagate affected contexts through dependency graph to finite fixed point; record witness paths; engineering convergence is separate and unresolved tradeoffs escalate.

Audit: PARTIAL. Finite set expansion for dependencies and lease propagation; graph cycle recognized as integration blocker.

Migration: Typed context-sensitive impact witness paths, convergence criteria and governed escalation.

Source: src/engineering.py:86-126; src/governor_g1.py:274-295; src/engineering_units.py:342-371. Tests: tests/test_slc003_canonical_units.py:147-162; tests/test_slc0032_unit_activity_leases.py:257-284.

AT-CA09-R02: Finite cyclic engineering dependency graph with unresolved constraint tradeoff → impact traversal terminates with witness; engineering closure remains blocked. Contributors: W01, W04.

## CA09-R03 — W05 / REFACTOR
Publish change and invalidate affected or uncertain leases atomically with output registration fencing. Unaffected pinned work may finish but does not imply new-revision acceptance.

Audit: PARTIAL. Read-only impact report and G1 proposal holds affected activities; no atomic publication with real workers.

Migration: Atomic change/lease invalidation/output fence; explicit new-revision acceptance.

Source: src/integration_closure.py:55-93; src/governor_g1.py:487-518; src/authority.py:348-383. Tests: tests/test_g1_governor_kernel.py:44-74; tests/test_v05_i2_7_9_conformance_and_governor.py:63-84.

AT-CA09-R03: Commit races with relevant change publication; unaffected pinned worker → atomic order fences affected/uncertain output; old snapshot output only for unaffected worker. Contributors: W01, W04.

## CA09-R04 — W05 / EXTEND_AND_GATE
Classify UNAFFECTED, REASSESS_REQUIRED, REEXECUTION_REQUIRED or UNKNOWN; retain historical records; evidence reuse under new revision requires explicit authorized assessment. Changed external tool/library/model digest defaults to requalification unless certified equivalent for scope/context.

Audit: PARTIAL. Scope authorization remains usable if fingerprint unchanged; exact integration pins views; no equivalence assessment or four-way evidence disposition.

Migration: Explicit reuse assessment for new revision; external fingerprint requalification default and certified equivalence.

Source: src/authority.py:300-345; src/exact_integration.py:85-94; src/integration_closure.py:71-93. Tests: tests/test_v05_i2_3_1_dependency_integrity.py:40-64; tests/test_v05_i2_6_exact_integration.py:55-62.

AT-CA09-R04: Existing acceptance under new revision; tool changed same filename; certified equivalence → require explicit reuse assessment; requalify; scoped authorized equivalence only. Contributors: W01, W04.

## CA10-R01 — W03 / EXTEND
Versioned realization decisions select approved profiles for NEW, REUSE, CUSTOMER, VENDOR, FOUNDRY or EXTERNAL at each scope; composite paths use child scopes. Product guarantees remain unchanged unless authorized change.

Audit: MISSING. Contract profiles and supplier IP binding are adjacent mechanisms, not a realization decision model.

Migration: Six approved versioned realization paths and scoped composite strategies; preserve guarantees.

Source: src/contract_profiles.py:147-180; src/exact_integration.py:63-94; src/obligation_completeness.py:128-185. Tests: tests/test_v05_i2_6_exact_integration.py:43-62.

AT-CA10-R01: Six realization values plus composite child scopes; change supplier → derive scoped versioned path; preserve product guarantee unless authorized change. Contributors: W02, W06.

## CA10-R02 — W03 / EXTEND_AND_GATE
Derive obligations from profile, applicability and bindings; require appropriate qualification and integration evidence for every path, including usage rights and delivery constraints. Vendor acceptance does not imply product acceptance. Changes invoke CA09.

Audit: PARTIAL. Profiles check structure, exact IP integration requires rights source and views manifest; independent qualification explicitly not established.

Migration: Realization-driven obligations for all six paths, rights/delivery verification and integration acceptance; governed changes.

Source: src/contract_profiles.py:147-180; src/exact_integration.py:63-94; src/obligation_completeness.py:128-185. Tests: tests/test_v05_i2_6_exact_integration.py:43-62; tests/test_core_purity_obligation_inventory.py:163-177.

AT-CA10-R02: Vendor evidence but no rights or integration acceptance; full qualified delivery → block; require path-specific and integration criteria. Contributors: W02, W06.

## CA11-R01 — W02 / EXTEND
Proven contradictions FAIL with qualified reproducible witness and source trace; missing, unsupported or suspected mandatory findings BLOCK. Preserve original claims and record options without automatic normative change.

Audit: PARTIAL. Generic checker distinguishes FAIL and BLOCKED; semantic findings feed completeness; customer changes revision-controlled.

Migration: Qualified witnesses and exact sources per finding, suspected contradiction record and authorized resolution history.

Source: src/canonical_semantics.py:278-332; src/contract_completeness.py:393-409; src/customer_transactions.py:84-168. Tests: tests/test_canonical_semantics_memory_fabric.py:55-69; tests/test_canonical_semantics_memory_fabric.py:80-91; tests/test_canonical_semantics_memory_fabric.py:162-169.

AT-CA11-R01: Proven contradiction; missing mandatory input; suspected contradiction → FAIL with witness; BLOCKED; BLOCKED pending qualified assessment. Contributors: W05, W06.

## CA11-R02 — W02 / EXTEND_AND_GATE
Check assumptions for satisfiability and unsupported circular reasoning; unresolved mandatory contradictions cannot be waived or provisionally passed. Resolve only through authorized revision and CA09 requalification.

Audit: PARTIAL. Specific contradiction checks and unit dependency-cycle blocker exist, not general assumption satisfiability.

Migration: Typed assumption discharge, circular proof rejection, contradiction non-waivability and authorized resolution requalification.

Source: src/canonical_semantics.py:268-332; src/engineering_units.py:342-371; src/contract_completeness.py:393-409. Tests: tests/test_canonical_semantics_memory_fabric.py:142-153; tests/test_slc003_canonical_units.py:155-162.

AT-CA11-R02: Mutually circular guarantees without basis; waiver/provisional attempt; authorized correction → block; deny bypass; revise and requalify. Contributors: W05, W06.

## CA12-R01 — W06 / EXTEND_AND_GATE
Every mandatory product requirement must be allocated or have an owned residual obligation. Composition requires qualified domain rule, compatible assumptions, explicit discharge and independent integration/system acceptance; budgets are not evidence.

Audit: PARTIAL. EU/CU requirement references, profile inventory and bounded integration checks; no general allocation/residual closure proof.

Migration: Mandatory allocation coverage, qualified composition, assumptions and independent system/integration evidence.

Source: src/engineering_units.py:278-285; src/obligation_completeness.py:139-185; src/exact_integration.py:45-94. Tests: tests/test_core_purity_obligation_inventory.py:116-125; tests/test_v05_i2_6_exact_integration.py:43-62.

AT-CA12-R01: All child criteria PASS but system assumption or residual open → parent closure BLOCKED until independent composition and residual acceptance. Contributors: W01, W03, W05.

## CA12-R02 — W06 / REFACTOR
Release requires exact approved snapshot, current applicable acceptance dimensions, composition and residual closure, discharged provisional origins, no unresolved mandatory findings, valid waivers and exact qualified manifest, independently authorized.

Audit: PARTIAL. Physical-release gate checks evidence kinds and prerequisites; top-level release flag derived from grant; no exact release manifest predicate.

Migration: Independent release record with exact snapshot/manifest, applicable dimensions, residual closure, provenance, findings and waivers.

Source: src/authority.py:169-227; src/authority.py:278-297; src/unified_sds.schema.json:210-233. Tests: tests/test_g1_governor_kernel.py:85-88; tests/test_v05_i2_1_schema.py:67-97.

AT-CA12-R02: Clean reports but wrong release manifest or snapshot; open origin; valid full current closure → deny; deny; independent release decision only. Contributors: W01, W03, W05.

## CA12-R03 — W06 / EXTEND_AND_GATE
Respect contractual delivery boundary; pre-silicon evidence cannot establish actual post-silicon performance or yield. Release-relevant changes invoke CA09.

Audit: PARTIAL. Integration report explicitly disclaims full closure; change impact is diagnostic only.

Migration: Explicit contractual delivery boundary and claim/evidence type restrictions, release dependency requalification.

Source: src/integration_closure.py:16-52; src/integration_closure.py:55-93. Tests: tests/test_v05_i2_7_9_conformance_and_governor.py:55-84.

AT-CA12-R03: Pre-silicon report used to claim measured yield; release dependency changes → reject claim; trigger requalification. Contributors: W01, W03, W05.
