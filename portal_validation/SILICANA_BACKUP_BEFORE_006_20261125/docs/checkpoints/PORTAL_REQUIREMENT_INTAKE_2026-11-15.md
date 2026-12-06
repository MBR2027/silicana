# SILICANA — Portal requirement intake increment — 2026-11-15

## Authority and mission
Founder decisions DR-PORTAL-001, TECH-PLATFORM-001 and A–F remain unchanged. Product Definition Studio is the permanent customer workspace; progressive SDS→microarchitecture is the parallel engineering-intelligence track. They share canonical SDS v0.5. Research-only internal mode. No cloud AI bills, external customer access, public deployment or product approvals authorized.

## What was actually changed
- Existing `services/api/app.py` candidate-creation endpoint gains one narrowly allowlisted research operation: `field_path=research.requirement_note`, scoped to an existing SDS node with a current parent engineering-digest pin. This is a **research intake record**, not a canonical SDS field or candidate amendment. The response and stored record explicitly carry `validation_scope=RESEARCH_NOTE_ONLY_NOT_CANONICAL_SDS_AMENDMENT`, `authority=NONE`, `independent_review=NOT_PERFORMED`, and `candidate_engineering_digest=null`.
- Existing `node.name` candidate operation remains in place, still copy-validated by canonical SDS and never written back; 256-char name bound now enforced explicitly.
- Existing TypeScript/React browser view adds a selectable operation and a research-note text area. Existing proposal/history retrieval displays a truthful label for notes without an SDS candidate digest.
- Existing `services/api/test_api.py` adds a focused integration test: durable note creation/readback, canonical SDS bytes identical, stale-parent rejection, unknown-scope rejection, prohibited-field rejection.
- **No changes in `sds-core/`**, governor G1/G2, SLC-002, E1 research, G5 model tests, or G6.1 FIFO oracle. No model call and no authority change. 

## Verification in authoring environment
- `bash scripts/run_tests.sh`: canonical SDS **311/311 PASS**, connected API **30/30 PASS**, G6.1 FIFO oracle **7/7 PASS**, Studio TypeScript compilation and JavaScript syntax PASS. Raw log: `evidence/PORTAL_PROGRESS_REGRESSION.log`.
- `python scripts/test_browser.py`: **BLOCKED** at Chromium `net::ERR_BLOCKED_BY_ADMINISTRATOR` accessing 127.0.0.1. This does NOT establish browser end-to-end acceptance.
- Actual PostgreSQL deployment/migration/restore not demonstrated; SQLite database present for local research only. React 16 bundled runtime remains unsuitable for public external deployment.
- The zipped SQLite DB was restored from the incoming archive after tests to prevent contaminating the delivery with test-generated records.

## Exact next single action — PORTAL-BROWSER-001
Run the already provided `python scripts/test_browser.py` on the founder's WSL machine (with Chromium and Playwright available and loopback browser navigation allowed); diagnose a real UI issue if observed, then add a browser test for `research.requirement_note` and restart/readback. Do not claim a browser PASS until observed. If WSL browser unavailable, preserve BLOCKED and instead run a genuine isolated PostgreSQL persistence acceptance; do not fabricate UI evidence.

## Independent engineering R&D track
Preserve G6.1 oracle and Qwen trial evidence (Qwen local trials on founder's WSL were not included in earlier ZIP). Next microarchitecture milestone remains **progressive SDS→qualified detailed μArch**, with bounded human guidance and a stronger model evaluated under a fixed contract, **not RTL-first**. No actual model passes engineering qualification yet.

## Restart instruction
“BéBé, resume SILICANA from `PORTAL_REQUIREMENT_INTAKE_2026-11-15.md`. Continue the permanent SDS Studio, first complete `PORTAL-BROWSER-001`, keep the separate SDS→μArch R&D track and founder decisions A–F. Do not restart SDS or substitute RTL generation for architecture derivation.”
