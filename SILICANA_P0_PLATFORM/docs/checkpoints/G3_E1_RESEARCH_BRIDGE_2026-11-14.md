# SILICANA Live Project Checkpoint — G3 E1 evidence bridge — 2026-11-14

## Preserved authority
Founder decisions A–F, DR-PORTAL-001 and TECH-PLATFORM-001 remain in force. `sds-core/` and its `SW1_PARENT.json` remain byte-for-byte unchanged. The E1-AB contractor deliverable is a **STRUCTURAL_ONLY_CANDIDATE** with NO_AUTHORITY_GRANTED. Its semantic model is not cycle-exact; independent semantic signoff, generative AI elaboration, founder acceptance and governed SDS write-back are NOT demonstrated.

## Built (additive, permanent candidate)
- Imported selected, immutable E1-AB engineering evidence into `research/e1_ab/`; pinned every file digest plus source archive SHA-256. This research artifact is NOT automatically promoted to SDS.
- Added two GET-only FastAPI endpoints `/api/v1/projects/sw1/e1/research` and `/api/v1/projects/sw1/e1/traceability`.
- On each read: revalidate canonical parent, every bundled evidence file hash, contract content digest, parent project/revision/engineering digest, option contract digest, proposal-only authority, unfrozen candidate and structural-only gate.
- Added a **read-only E1 architecture candidate** tab to connected Studio showing alternatives, rationale, scope, contract choices and compliance evidence. All authority remains disabled. Frontend compilation passes.
- Added five new adversarial/research API tests, including file tampering, altered parent pin with refreshed file hash, and no POST permission.

## Independently run
- Existing SDS regression: 311/311 PASS.
- Studio/backend API regression: 15/15 PASS (10 previous + 5 new).
- Persistence export / tamper detection / restore: PASS on SQLite, unchanged.
- SHA-256 of source E1-AB delivery: `39117ab963bc4ad57ae5a76d59fa7419810bcbfe3d51379b29aa8e4ba8824d6e`.

## Explicit blockers / nonclaims
- Browser E2E not accepted: previous local navigation attempts blocked by environment policy; another attempt did not complete within bounded execution time. Studio UI is compiled and API-tested only.
- No PostgreSQL server exists in the current runtime; actual PostgreSQL migration/backup/restore remains pending.
- Old bundled React v16, lack of customer auth and tenant isolation prohibit external deployment.
- No AI generation or paid model call was performed; no SLC-002 write-back, research acceptance, RTL, production dispatch, or public customer access.

## Exact next gates
1. Run browser E2E on a developer machine / runner that permits loopback navigation, fix real UI defects and modernize React before customer access.
2. Run a disposable PostgreSQL instance and prove schema migration + proposal persistence + export/restore. Do NOT claim this from SQLite only.
3. Begin **progressive, bounded AI elaboration research** from canonical SDS with an explicit one-scope task, provenance, independent evaluation and subsequent related-scope reconciliation; preserve current provisional E1 candidate.
4. When legal/IP/security permits, add authenticated organization-scoped entitlements; subscription/billing later.

## Resume instruction
“BéBé, resume SILICANA from G3 E1 bridge checkpoint. Preserve SDS v0.5 and all research authority restrictions. Close the next executable acceptance gate without redesigning the factory.”
