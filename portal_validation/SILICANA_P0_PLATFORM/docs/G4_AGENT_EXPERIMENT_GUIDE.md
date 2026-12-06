# SILICANA G4 — Minimal Research Experiment Guide

## Local prerequisites
Python with current FastAPI/SQLAlchemy/Pydantic dependencies, TypeScript compiler for rebuilding Studio; optional Ollama service and an appropriately licensed local model.

```
cd SILICANA_P0_PLATFORM
python scripts/db_migrate.py
bash scripts/run_tests.sh
bash scripts/run_local.sh
```

Visit `http://127.0.0.1:8000/` (see `run_local.sh` for the actual port). Open **Progressive E1 experiments**.

## API transaction boundaries
1. `POST /api/v1/projects/sw1/progressive/sessions` creates a research-only session pinned to actual SW-1 SDS and the current E1 research contract.
2. `GET /api/v1/projects/sw1/progressive/sessions/{id}/next` returns the exact bounded task packet. Send it to an agent/model of choice. No API cost incurred by the Studio.
3. `POST /api/v1/projects/sw1/progressive/sessions/{id}/stage1` submits `{"candidate":{...},"provenance":"EXTERNAL_AGENT_UNVERIFIED","model_id":"..."}`.
4. Re-fetch `/next`; the CSR/status task includes the validated stage1 SHA-256 and required dependency context.
5. Submit `/stage2` with its `upstream_candidate_sha256` exactly matching the recorded stage1 candidate digest.
6. `GET /api/v1/projects/sw1/progressive/sessions/{id}` retrieves stage records. `GET /api/v1/projects/sw1/progressive/sessions` lists recent sessions for restart recovery.

Local inference is **off by default**. After the operator installs a local model, chooses its license and sets `SILICANA_LOCAL_AI_ENABLED=1` and `SILICANA_OLLAMA_MODEL`, calling `/local-generate` may return raw local-model output. It is never auto-committed, and model provenance alone does not establish independent quality or engineering authority. No cloud provider is used.

## Required independent evaluator questions
- Did the AI truly originate the design alternative, rather than being supplied the contractor's candidate?
- Are all normative contracts preserved? Are alternatives materially distinguishable and tradeoffs grounded?
- Did stage2 use the **actual** upstream candidate and identify FIFO/CSR/counter dependencies correctly?
- Can a deliberate upstream change trigger targeted requalification without restarting unrelated scopes?
- Is there observable engineering evidence beyond JSON structural checks?

If any answer cannot be supported, record **FAIL/INCONCLUSIVE** without requesting another general-purpose framework expansion.
