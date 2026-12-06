# SILICANA G4 — Progressive Two-Stage Research Engineering Checkpoint

Date: 2026-11-14. Status: **ORCHESTRATION IMPLEMENTED, RESEARCH FIXTURE TESTED; ACTUAL GENERATIVE ELABORATION NOT YET DEMONSTRATED**.

## Founder architecture continuity
- Preserve **canonical SDS v0.5**, SLC-002 write-back adapter, G1/G2 and founder decisions A–F. No canonical SDS source changed.
- Engineering goal: bounded progressive transactions that converge with explicit dependency identity, not one-shot full-chip microarchitecture generation.
- Maintain Product Definition Studio as the future customer portal and internal factory control plane.
- AI paid API cost: $0; opt-in local-only adapter available but not run or evaluated in this environment.

## Verified today
- Canonical SDS unchanged: **311/311** tests passed; 56 SDS source/test files byte-identical with G3 ZIP.
- Connected Studio/API suite: **24/24** tests passed, including 9 new progressive workflow tests.
- TypeScript compiles; JavaScript syntax check passes.
- Research-stage API: create pinned session -> stage1 ingress FIFO candidate -> stage2 CSR/status candidate consuming exact stage1 SHA-256.
- Rejects stale upstream hash, premature stage2, repeated stage submission, FIFO depth/bypass/latency/order inconsistencies; strict Boolean-vs-int constraints.
- Research event records survive process restart and are read back with content-digest checks; recent sessions discoverable without an ID.
- Browser Studio now offers `Progressive E1 experiments` with exact task packet, external agent JSON submission and per-stage record visibility.
- Research-only provenance is enforced. `generative_ai_demonstrated=false` independent of any user-supplied metadata. No write-back/RTL dispatch or founder approval.
- Local Ollama adapter exists with explicit enable flag and loopback URL restrictions; does NOT run automatically, and raw outputs are never automatically accepted.

## What this does **not** demonstrate
- This test uses manually defined **TEST_FIXTURE** candidates, not genuine AI outputs.
- Stage1/2 validators check selected structural constraints and provenance, not cycle-exact function or silicon PPA.
- No independently reviewed microarchitecture, no successful SDS write-back, no qualified engineering learning and no AI training.
- No production security/authentication/multi-tenant isolation; do not expose outside 127.0.0.1.
- Browser E2E and PostgreSQL server gates remain unverified in this execution environment.

## User journey / next gate
1. Install dependencies already documented, `python scripts/db_migrate.py`, `bash scripts/run_local.sh`.
2. Open local Studio -> `Progressive E1 experiments`, create a research session, inspect exact bounded task packet.
3. Optional: run a locally installed and appropriately licensed Ollama model via local API; by default disabled. The manually submitted agent output is recorded as `EXTERNAL_AGENT_UNVERIFIED` and is never considered approved.
4. Stage2 receives the pinned stage1 output and must explicitly reconcile FIFO occupancy and reset dependencies.
5. Independently evaluate **actual agent-generated** alternatives under a fixed one-off research rubric. Founder approval is a separate gate. If model capability is inadequate, record a failed experiment and stop; don't create endless validator work.
6. Then, only if explicitly authorized, exercise existing SLC-002 research-only write-back under independently reviewed evidence.

## Acceptance control
G4-A (workflow and persistence): passed in API-level tests with fixtures.
G4-B (actual local AI generation and progressive reasoning): NOT TESTED.
G4-C (independent semantic quality and convergence): NOT TESTED.
G4-D (research SDS write-back): NOT AUTHORIZED.

## Stable restart point
Use this G4 ZIP as the new latest platform source. The previous G3 archive is the preserved input baseline. Do not rebuild the frontend or SDS anew. The next experiment is one real local AI attempt (or transparent no-model blocking report), not a full-spec generation project.
