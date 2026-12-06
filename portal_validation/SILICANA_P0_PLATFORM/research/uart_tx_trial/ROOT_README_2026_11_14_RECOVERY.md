# SILICANA P0 — G2 persistence foundation, with G1 browser qualification still open

**Research-only, local-only source delivery** (November 14, 2026). Continues, does not redesign, the G1 connected Studio and unchanged canonical SDS v0.5.

## Verified executable engineering
- Canonical SDS: 311/311 regression tests, unchanged core.
- Connected Studio/FastAPI: 10/10 integration tests.
- Explicit database schema v1: `scripts/db_migrate.py`, idempotent initialization, ledger-enforced, **no automatic schema creation on API import**.
- SQLAlchemy-defined, PostgreSQL-portable schema for internal proposal/event persistence; actual PostgreSQL server/migration **not tested**.
- Research evidence export + restore: `scripts/research_archive.py`, validated with independent source/target SQLite databases, integrity checks, parent-SDS source pin, no overwrite, and readback after restore.
- Paid AI calls: none; canonical SDS write-back: none; customer authentication: none; external hosting: none.

## Run locally
Requirements Python 3.11+, `pip install -r services/api/requirements.txt`, TypeScript `tsc` for rebuilding. React v16 is bundled for offline testing and **not acceptable for external deployment**.

```bash
bash scripts/run_tests.sh
python scripts/test_persistence.py
bash scripts/run_local.sh
# visit http://127.0.0.1:8765/
```

For a separate research DB, set `SILICANA_DB_URL=sqlite:////absolute/path/research.sqlite3` before running `scripts/db_migrate.py` or `scripts/run_local.sh`. The start script explicitly invokes the idempotent migration command.

Backup and restore must be performed against **different empty migrated DBs** and the exact source-pinned SDS:

```bash
python scripts/research_archive.py backup /path/to/offline-research-backup.json
# in a separate environment, with a *fresh empty migrated database*:
python scripts/research_archive.py restore /path/to/offline-research-backup.json
```

**Not a production recovery mechanism**: this archive is narrowly scoped to internal research proposals/events and requires the unchanged parent snapshot; not a PostgreSQL physical backup, not a customer data migration, not an append-only tamper-proof event store.

## Browser gate: still OPEN
A real browser automation script is provided at `scripts/test_browser.py` and starts a local API, then attempts browser-level proposal/restart/readback. Chromium launches, but browser navigation is blocked by execution environment administrator policy (`net::ERR_BLOCKED_BY_ADMINISTRATOR`). **No browser E2E PASS is claimed.** Run on a permitted developer machine or GitHub Actions browser runner before accepting G1.

## Long-term trajectory
Existing SDS v0.5 stays the authoritative engineering engine. Portable relational persistence, explicit version management, evidence/learning records and a local-only portal are permanent components. Future gates: real browser E2E; real PostgreSQL migration + backup/restore; up-to-date React runtime; authentication & tenant isolation before any customer exposure; real bounded E1 integration. No subscriptions or cloud AI yet.

See `docs/checkpoints/NEXT_SESSION.md`.

## G3 research-evidence bridge extension
The connected Studio now has a read-only E1 architecture tab and two `/api/v1/projects/sw1/e1/*` GET endpoints. These expose digest-pinned historical research candidate artifacts, **not** approved engineering decisions. They fail closed on file tampering and parent-pin mismatch. The upstream contractor source archive is `E1_AB_FINAL_CORRECTION_2026-11-14.tar.gz` (SHA-256 pinned in `research/e1_ab/SOURCE_PIN.json`). See `docs/checkpoints/G3_E1_RESEARCH_BRIDGE_2026-11-14.md`.

## G4 — Progressive two-transaction research interface (additive)

See `docs/checkpoints/G4_PROGRESSIVE_TWO_STAGE_2026-11-14.md` and `docs/G4_AGENT_EXPERIMENT_GUIDE.md`. G4 adds a real persisted, pinned buffering -> CSR/status task sequence and local-only opt-in model adapter. The model was **not** run in this delivery; end-to-end fixture tests are not evidence of AI engineering intelligence. No canonical SDS authority or research write-back is granted.

## G5 Local-AI trial (2026-11-14)
The existing progressive research API is now paired with `scripts/g5_trial.py`, a reproducible **fail-closed** two-stage local-model trial runner. See `docs/checkpoints/G5_LOCAL_INFERENCE_TRIAL_2026-11-14.md` for commands, acceptance rubric, and evidence. `--probe` is nonmutating; `--run` requires an actual enabled local Ollama model and never substitutes fixtures or calls a paid API. This delivery establishes trial execution machinery, **not** proven generative AI engineering; no compatible local inference runtime was available in the build environment.
