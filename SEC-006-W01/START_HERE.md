# SEC-006 W01 / CP01 — executable bounded checkpoint, Rev0

Founder review pending. The W01 implementation is additive, in a separate Python module; no Core v1.0 files or tests were edited. The target runtime does not import or expose legacy dispatch or authorization functions. W02–W06 and A01 were not executed or implemented.

## Reproduce
Requires Python 3, pytest (tested 9.0.2), and the original legacy suite dependencies (including jsonschema). Tested on Linux Python 3.13.5 with SQLite. Run from this directory:

    bash run_checkpoint.sh /absolute/path/to/SILICANA_CORE_V1_A01_STAGE1_BLIND_BENCHMARK_2026-11-30\(1\).zip

The exact archive SHA-256 is enforced. The runner extracts it into a temporary directory, runs the original tests with src on PYTHONPATH, checks all 148 inventory members before and after and rejects non-green counts. No A01 commands are called. CP01-08 runs the legacy lane as part of CP01. Logs contain the real executed results. A preliminary collection without PYTHONPATH failed; the corrected invocation collected and passed all 477 tests.

## Code and boundaries
`w01.py` implements a local SQLite transaction boundary with separate A records and effective test head, B synthetic events, C artifacts/evidence/assessment, and historical import tables. SQL triggers reject update/delete on the immutable tables; API inserts reject duplicate identities. A proposal/review/publish sequence supports the bounded scope A structural annotation, with distinct synthetic role labels and atomic compare-parent publication. Historical imports retain exact original bytes without converting legacy flags into authority. Artifact bytes and digest are retained in C; corrections append explicitly linked records. Independent assessment records are blocked on unqualified criteria. Acceptance, grant, dispatch and release fail closed. No hardware qualification is implied. `fixtures/CP01_SAMPLE.sqlite` and its JSON view are a synthetic persisted example, not a product approval. Do not treat test labels as authenticated principals.

## Scope limitations / unsupported capabilities
- Local trusted SQLite process and synthetic roles only; not a production identity/authorization system or protection against privileged database tampering. The public test transaction helper is not a production security boundary.
- A publication is a synthetic structural annotation on the pinned fixture; no general-purpose specification editor or qualified schema/semantic engine. The BASELINED label applies only to the test structural scope. Mandatory hardware obligations remain blocked.
- No production execution leases, TTL/fencing, external artifact qualification, applicability engine, certified equivalence, selective requalification, or release. No positive authoritative engineering acceptance path is implemented in W01; assessment records are immutable and acceptance fails closed. Zero approval/lease/acceptance counters represent disabled capabilities, not a production query engine.
- CP01-07 exercises two concurrent local SQLite writers; no distributed concurrency or security certification. CP01-09 tests independent-process reload of a SQLite backup, not disaster recovery.
- No legacy platform deployment or UI changes, no local WSL run by the assistant. Historical lane stays isolated and is not a supported authoritative execution path.

## Rollback
Stop using this additive module. Retain its database and logs unchanged for review. Continue using the original frozen archive for historical regression only; do not merge historical grants into a target store. For any further checkpoint, use a new database or a copy of the preserved sample; do not mutate the shipped checkpoint. No changes to frozen baseline are required to roll back.

Stop at CP01 founder review; no W02–W06 authorization.
