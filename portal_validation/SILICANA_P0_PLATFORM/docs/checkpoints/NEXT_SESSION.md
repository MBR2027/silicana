# SILICANA Live Checkpoint — G1/G2 research foundation — 2026-11-14

## Authoritative continuity
Founder decisions A–F, DR-PORTAL-001 and TECH-PLATFORM-001 remain in force. The bundled `sds-core/` is the preexisting SDS v0.5 research baseline. Parent `sds-core/SW1_PARENT.json` is research-only, not implementation authorized. No founder approvals, cross-project learning authorization, RTL or dispatch have been added.

## Completed this session
1. Preserved 311/311 canonical regression and 10/10 API tests.
2. Removed silent schema `create_all` at app import, added explicitly invoked and version-checked v1 bootstrap (`scripts/db_migrate.py`). Backend checks v1 version; refuses uninitialized DB.
3. Added research-only deterministic JSON evidence export/restore, content hashing, parent SDS digest and SHA pins, record checks, no overwrite.
4. Demonstrated isolated database export/tamper rejection/restore/readback, `PERSISTENCE_TEST_PASS`.
5. Authored Playwright real-browser E2E harness; its navigation was blocked by administrator environment policy, so full UI acceptance stays OPEN.

## Evidence and limitations
- `evidence/regression_G2.log`, `evidence/persistence.log`, `evidence/browser_attempt.log`, `evidence/package_sha256.txt`.
- Actual PostgreSQL server, database migration, physical backup/restore NOT verified.
- Old bundled React runtime NOT production-safe.
- No auth or tenant security. Bind ONLY to 127.0.0.1. Never deploy publicly.

## Next prioritized gates (no framework reinvention)
1. G1: Run `python scripts/test_browser.py` on browser-enabled runner; repair real UI defects if any.
2. G2: Run v1 migration and read/write/export/recovery against actual PostgreSQL in a disposable local container; keep SQLAlchemy model and APIs unchanged. Verify correct locking, backups, and schema compatibility.
3. Security gate: replace React16 with a supported version and verify modern browser build; add proper project-scoped user authentication and server-side tenant authorization BEFORE remote customer use.
4. G3: bind bounded, independently reviewed E1 transaction artifacts as *research-only* records with no authority escalation.
5. Keep local AI disabled until the provider-neutral gateway is benchmarked.

## Resume phrase
“BéBé, resume SILICANA from the G1/G2 November 14 checkpoint. Preserve canonical SDS v0.5. Complete the first pending gate; do not redesign the architecture.”


## 2026-11-15 ADDITIVE UPDATE — CURRENT RESTART POINTER
Read `PORTAL_REQUIREMENT_INTAKE_2026-11-15.md` first. Latest proven gate: scoped research requirement note intake API and compiled portal UI; next: `PORTAL-BROWSER-001`. G6.2 RTL-first priority superseded by parallel portal + SDS→μArch R&D founder direction, not by a new technical approval.
