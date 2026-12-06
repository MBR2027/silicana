# SILICANA — PORTAL-REQ-QUAL-006

This is a **source-only additive patch**, NOT a replacement for the founder's live WSL project/database. Do not unzip its source files directly over your working project.

## Before installation

- Preserve the live WSL project and local database/evidence backups, including PostgreSQL separately if active.
- Stop the local Studio server using Ctrl+C.
- Extract this ZIP to a **separate temporary folder**, not inside/over the live project.
- Work from the live `SILICANA_P0_PLATFORM` root; run the installer from the extracted folder:

```bash
python3 /path/to/extracted/install_portal_req_qual_006.py /path/to/SILICANA_PORTAL_REQ_QUAL_006.zip
```

The installer checks exact source hashes for the existing candidate-004 backend, UX-005 TypeScript/JS, and canonical parent before changing source. It creates versioned code backups, then adds the API, advisory checklist, Studio view and tests. It does not write `db/`, `evidence/`, `sds-core/` or the canonical parent. A baseline mismatch is a stop condition, **not** a reason to force an overlay.

## Founder WSL acceptance

From the existing project root, with the local Python environment activated:

```bash
python scripts/test_browser_req_qual_006.py
```

Expected success marker:

`PORTAL_REQ_QUAL_006_BROWSER_PASS`

If browser dependencies are missing, do not claim browser acceptance. The narrower API/process smoke test is:

```bash
python scripts/test_http_req_qual_006.py
```

Restart the Studio via `bash scripts/run_local.sh` and open `http://127.0.0.1:8765/`. Select `SUBSYS:INGRESS`, then **Evidence history**. For the existing schema-only SDS research candidate, choose **Run advisory requirement review**; read its open questions and optionally record a scoped human clarification.

**No approval button exists. Nothing writes back to canonical SDS.** A schema-valid candidate and a generated report do not establish semantic qualification or implementation readiness.

See `docs/checkpoints/PORTAL_REQ_QUAL_006_2026-11-25.md` for evidence and limitations.
