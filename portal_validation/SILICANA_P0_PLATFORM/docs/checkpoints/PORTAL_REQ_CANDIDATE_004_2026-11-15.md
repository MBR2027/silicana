# SILICANA — PORTAL-REQ-CANDIDATE-004 / 2026-11-15

## Status
Implemented and software-regression tested, **not yet browser-accepted on founder WSL**.
Permanent additive update to existing Product Definition Studio. Original SW-1 research parent and SDS v0.5 validators remain unchanged. This milestone is intentionally **schema-only candidate preparation**, not semantic qualification, not human approval, and not a canonical-SDS write-back.

## Context
Founder manually entered scoped ingress buffering requirement in Studio on Nov 15. Studio recorded it as `research.requirement_note` with status `PROPOSED`, scope `SUBSYS:INGRESS`, a proposal UUID and rationale. That specific record lives in the founder's local database, not this archive; DO NOT overwrite that database.

## Implemented
- POST `/api/v1/projects/sw1/proposals/{proposal_id}/sds-candidate` for founder-local proposed research requirement notes only.
- Source note SHA and pinned original SDS engineering digest/file SHA checked. Reject stale or tampered notes and wrong types.
- Clone original canonical SDS into a detached research candidate snapshot; append `REQUIREMENT` node and `RELATED_TO` scope edge. Schema uses existing SDS v0.5 kinds and validator, and keeps maturity EXPLORATION and all authorizations false.
- Store complete candidate snapshot, its digest, validation issues, source-note provenance, and an immutable audit event in existing `research_proposals` / `research_events` tables; no migration, new domain model or source writes.
- Repeated action is idempotent and returns the previous prepared candidate.
- Studio Evidence History displays **Prepare research SDS candidate**, clearly separates schema checks from semantic qualification and authority.
- Browser test `scripts/test_browser_requirement_candidate.py` uses its own temporary SQLite database, checks browser submit -> prepare -> persisted readback after server restart -> unchanged parent.

## Evidence here
- Canonical SDS: 311/311 PASS
- Portal API: 32/32 PASS (30 existing + 2 new)
- G6 FIFO oracle: 7/7 PASS
- TypeScript compilation and node JS syntax: PASS
- Browser-003: BLOCKED in authoring environment (Playwright Chromium binary missing); must run on founder WSL, which previously passed browser-001 and browser-002.
- No PostgreSQL live-browser run in this package. Previous founder native PostgreSQL data-003 PASS stands as reported.

## Security / cost / authority
- Internal localhost founder-only mode. No external users or tenant security assurance.
- No paid model calls, GPU rental, billing or new dependencies.
- Snapshot remains a **proposed research object**, never adopted as authoritative product intent; neither validation PASS nor UI action qualifies architecture semantics.
- Candidate generated from user research note only, never unreviewed AI output auto-promoted.

## Next ONE action
1. Apply additive source update without overwriting `db/` or `evidence/` (installer included).
2. Run `python scripts/test_browser_requirement_candidate.py` in the existing WSL .venv and report exact `PORTAL_BROWSER_003_PASS` or error.
3. Open existing Studio history for the actual founder requirement and click `Prepare research SDS candidate`; inspect candidate status, full data and provenance via API if desired.
4. **Following gate:** Design a bounded semantic qualification checklist and explicit founder decision with current SDS v0.5 authority mechanics, before proposing approved product intent. Do NOT auto-accept or write back.
