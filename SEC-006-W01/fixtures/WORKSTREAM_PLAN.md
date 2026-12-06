# Sequencing and acceptance checkpoints

Order: W01 → CP01 (mandatory independent founder gate) → W02 → W03 → W04 → W05 → W06. W02/W03 design may be parallel after CP01, but W03 acceptance depends on W02; no production integration until all dependent gates. W04 uses conservative whole-snapshot invalidation and no production dispatch until W05 atomic selective coordination is proven. W06 release disabled until all earlier acceptance and CA12 evidence. This is a proposed sequencing plan, not authorization to implement.

| Workstream | Inputs | Deliverable / exit | Risks |
|---|---|---|---|
| W01 | frozen baseline, CA06/08 and authority seams | separated logical stores, historical import, scoped maturity, immutable ledger foundation; CP01 | M01 M02 |
| W02 | CP01 | typed extension registry, scoped applicability, abstract intent vs physical edge semantics, contradiction findings | M05 M08 M10 |
| W03 | CP01 + W02 | six realization profiles, authoritative technology binding and qualification projection | M03 M12 |
| W04 | CP01 + W02 + W03 | delegated authority and fenced scoped execution, no production dispatch pending W05 | M04 |
| W05 | W04 + earlier registries | reviewed field dependencies, cycle-safe impact, atomic fencing and independent reuse | M06 M07 M11 |
| W06 | W01–W05 | composition, residual obligations and exact manifest release gate | M09 |

## CP01 — mandatory standalone checkpoint after W01

Scope: demonstrate separation without relying on W02–W06 implementations. Use bounded synthetic records, no hardware or A01. Bootstrap test principals with explicit test-only authority (no production identity claim). Disable all production execution, qualification and release paths; no placeholder TRUE for missing later capability. Legacy view remains readable and cannot grant authority. Preserve original bytes and digest. New logical records use distinct namespace and immutable exact references. Scope-specific maturity INTAKE→DEFINED→REVIEWED→BASELINED with independent spec review and explicit publication. W01 ledger supports append-only artifact/evidence/assessment/acceptance shape and rejects overwrite; later work supplies complete technology/applicability and production authority. No claim of full CA08 closure at CP01.

| Check | Fixture/action | Required observable result |
|---|---|---|
| CP01-01 | import historical SDS with positive approval and evidence flags | exact original digest recoverable; new authoritative approvals/acceptances/leases = 0 |
| CP01-02 | try mutation of A through B event or C tool PASS | denied; effective A snapshot and maturity unchanged |
| CP01-03 | approve scope X with distinct test reviewer/publisher, leave Y intake | X baselined, Y intake; no execution grant |
| CP01-04 | append evidence E, attempt same ID with different bytes, append correction E2 | overwrite rejected; E preserved; correction explicit, no automatic acceptance |
| CP01-05 | missing or inaccessible artifact; producer attempts acceptance | closure denied; independent principal required in test harness |
| CP01-06 | import legacy release candidate and call target release/dispatch | deny, no effects; historical label accessible |
| CP01-07 | concurrent publication using same parent | at most one effective successor, loser rejected; test-only atomicity proof, no production assurance |
| CP01-08 | compare original archive, run original 477 in isolated environment when implementation authorized | all original expectations preserved; failures block; any changed target expectation separately approved |
| CP01-09 | export checkpoint and reload independently | identical immutable records/digests and derived state; no authority gained on reload |

Checkpoint deliverables: code snapshot and hashes, read-only import report, separated state fixtures, positive/negative test logs, historical regression log, explicit unsupported capability inventory, rollback instructions. Founder must accept CP01 before W02–W06 implementation. No CP01 test has been executed in SEC-004. Rollback selects preserved prior checkpoint, never rewrites ledger; disable target writes/releases, retain records and any supersession history. Historical compatibility is not permission to dispatch from legacy runtime.

## Subsequent acceptance
Each workstream executes owned AT requirements and cross-workstream prerequisites, with exact input/output and negative-case evidence. W01 partial foundations do not mark CA08 fully closed; W04/W05/W06 must jointly demonstrate later predicates. W06 final gate requires every AT test and applicable pilot scenario under qualified predicates; no real tapeout authorization from synthetic evidence. SEC-005 reference product is separate founder-authorized work before SEC-006 implementation. Workstream acceptance is separate from product release.

