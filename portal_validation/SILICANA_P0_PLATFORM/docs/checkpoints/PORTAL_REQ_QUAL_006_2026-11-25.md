# SILICANA — PORTAL-REQ-QUAL-006 implementation checkpoint

**Build status:** Isolated implementation and software tests passed; **FOUNDER WSL BROWSER ACCEPTANCE PENDING**.  
**Date:** 2026-11-25 America/Los_Angeles.

## Parent and authority

- Built additively against the supplied PORTAL-REQ-CANDIDATE-004 backend and accepted PORTAL-UX-005 Studio source overlay.
- No change to `sds-core/`, `SW1_PARENT.json`, canonical SDS v0.5 schema, G1/G2, SLC-002, SW-1 exploration parent, database schema, or existing research records.
- Parent source SHA-256 in isolated source package: `6304789a0263af04118153f9ea8cc3d09eb0948b83e7ff4a8ca22ccaeedc40f7`. The live founder WSL pin MUST be checked before installation; source packages are not a live WSL backup.
- All created records have research status `PROPOSED`, authority `NONE`, semantic qualification **NOT_SEMANTICALLY_QUALIFIED**. No SDS write-back, self-approval, RTL dispatch, tenant authority, AI calls, or billing.

## Deliverable

1. `POST /api/v1/projects/sw1/proposals/{candidate_id}/requirement-review` generates one idempotently stored, source-pinned advisory report for `SUBSYS:INGRESS` candidates only.
2. Report pins source note ID and hash, schema-only candidate ID and record hash, candidate snapshot SHA-256, and canonical parent engineering/file SHA; validates source/record integrity before construction.
3. Conservative checklist distinguishes **ESTABLISHED** SDS scope identity, **UNRESOLVED** independent proof/consistency, and **REQUIRES_CUSTOMER_CLARIFICATION** for handshake, ordering, reset, loss/duplication, backpressure and interfaces. **CONFLICTING** is an available state but not inferred without evidence. Literal note-term observations are explicitly not semantic proof.
4. `POST /api/v1/projects/sw1/proposals/{report_id}/review-response` appends a scoped founder clarification with no authority or automatic effect on the candidate. Pydantic rejects extra approval/status fields.
5. Existing Evidence History displays linked report, source pins, findings, and responses underneath the schema-only candidate. It never presents an approve button or claims automatic semantic qualification.
6. Uses the existing `research_proposals` and `research_events` persistence tables: no DB migration.

## Tests executed on isolated reconstructed source

- Canonical SDS: **311/311 PASS**.
- Portal API: **36/36 PASS** (prior 32 + 4 new tests).
- FIFO oracle: **7/7 PASS**.
- TypeScript compilation and compiled JavaScript syntax: **PASS**.
- `scripts/test_http_req_qual_006.py`: **PASS** — temporary SQLite, real HTTP server process, advisory report and human clarification, process restart/readback, SDS pin unchanged.
- `scripts/test_browser_req_qual_006.py`: **NOT EXECUTED HERE**. Playwright Python installed, but Chromium binary absent and browser download returned HTTP 403. Must run on founder's WSL with installed Playwright Chromium.

## Explicit engineering gaps

- This review is a question/evidence checklist, **not** independent semantic verification or a specification engine.
- No authoritative definitions yet for acceptance handshake, ordering granularity, reset/flush, loss/duplicate observation points, backpressure invariant, applicable interfaces, quantitative verification criteria, or complete dependency closure.
- Existing `REQ:CONTROL` has unresolved detailed protocols; advisory report records reference, not a conflict verdict.
- Existing server-side sequential idempotence is not a production concurrency guarantee.
- No live founder SQLite/PostgreSQL migration or acceptance was performed; the isolated test databases are disposable.
- No production-ready security, customer tenancy, hosting, billing or licensed AI is claimed.

## Required founder acceptance gate on existing WSL machine

1. Save the authoritative live project and configured datastore, including `db/`, `evidence/`, `local_code_backups/`, private configs and separately backed-up PostgreSQL if used. Do not overwrite any live source before backup.
2. Stop `run_local.sh` with Ctrl+C. Use the included **fail-closed** installer against the exact existing UX-005 baseline. If hashes differ, STOP and request reconciliation; do not force-copy files.
3. Activate the existing WSL `.venv` with Playwright and `httpx2`; run `python scripts/test_browser_req_qual_006.py`.
4. Confirm `PORTAL_REQ_QUAL_006_BROWSER_PASS` from a real browser, persistent report and clarification after server restart, no SDS parent mutation, and no promotion/approval affordance.
5. Open the Studio → `SUBSYS:INGRESS` → **Evidence history** and inspect the existing founder requirement and linked candidate. Generate the advisory review; do not treat any checklist result as qualified product intent.
6. Capture exact acceptance output and SHA pins in the live restart checkpoint. If anything fails, keep the last accepted UX-005 baseline.

## Parallel R&D track retained

Progressive SDS→microarchitecture research remains separate. G5 local AI models did not establish correct FIFO microarchitecture; the G6.1 behavioral oracle is a qualification aid only. Do not divert to RTL-first or fabricate acceptance.
