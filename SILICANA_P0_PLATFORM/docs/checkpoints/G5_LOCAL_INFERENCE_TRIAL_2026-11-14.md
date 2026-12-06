# SILICANA G5 — Actual Local-AI Trial Gate (2026-11-14)

## Objective
Demonstrate **real** local-model generation of two connected, scoped engineering proposals (BUFFERING then CSR_STATUS), with the second consuming the actual first-stage candidate hash. Keep the canonical SDS unchanged. G5 remains **NOT DEMONSTRATED** in this environment.

## Current evidence
- G4 source baseline preserved, including canonical SDS v0.5 core and SW-1 research parent.
- Existing 311 SDS tests PASS, 29 Studio/API tests PASS (including five new G5 fail-closed tests). See `evidence/G5_REGRESSION.log`.
- No installed or reachable Ollama instance, model or compatible local inference runtime; probe reports `LOCAL_AI_DISABLED`, `available: false`, `real_inference_completed: false`. See `evidence/G5_PROBE.json`.
- NO inference was performed; no fixtures were represented as model-generated work; no paid APIs were used.

## New permanent addition
- `scripts/g5_trial.py` runs `--probe` without creating research sessions. With `--run`, it invokes existing `/local-generate` for two stages, parses true model output (never supplies scripted candidate fallback), submits candidates using the existing non-authoritative research APIs, captures source pins and per-stage output hashes, and writes a result record.
- Fails closed if the local model is missing, disabled, refuses valid JSON, or emits contract-invalid outputs. Does not patch outputs to make them pass.
- Independent engineering QA is still mandatory; even successful real model output means `PENDING_INDEPENDENT_QA`, not accepted design semantics.

## Execute the real experiment on a local computer with a suitable licensed model
From `SILICANA_P0_PLATFORM`:

```
mkdir -p db
python scripts/db_migrate.py
python scripts/g5_trial.py --probe
# Install Ollama and an appropriately licensed model OUTSIDE this package.
# Confirm `ollama list` includes the precise desired model identifier.
export SILICANA_LOCAL_AI_ENABLED=1
export SILICANA_OLLAMA_MODEL='<installed model identifier>'
python scripts/g5_trial.py --probe
python scripts/g5_trial.py --run
```

No remote/cloud model fallback is permitted. `--run` writes `evidence/g5_trials/g5_<session>.json` for every started experiment, recording failure or success. In this local implementation, the G4 submission API conservatively uses the label `EXTERNAL_AGENT_UNVERIFIED`; the separate G5 evidence document records actual local adapter provenance and raw generated content. It does **not** constitute independent or authenticated attestation.

## Fixed evaluation rubric / stop rule
- **R1 actual inference:** Verify actual local model response and raw-output hash, no fixture fallback.
- **R2 contract compliance:** Validate each stage against fixed SDS contract; record rejected models without relaxing contract.
- **R3 progressive dependency:** Stage2 receives exact hash of stage1, uses FIFO occupancy/reset semantics without silently overwriting stage1.
- **R4 engineering merit:** Independent engineer assesses architecture plausibility and evidence plan; structural validation alone is insufficient.
- **R5 authority and learning:** Parent digest/file hash unchanged; outputs unreviewed; failure captured as experience, never auto-promoted as learning authority.

One first-pass experiment per model configuration; on failure, record FAIL or INCONCLUSIVE and decide whether a different capable model is justified. No indefinite validator expansion, no model training claims, no founder approval and no write-back.

## Unclosed gates
- Actual local-model AI generation: **BLOCKED_NO_LOCAL_MODEL**.
- G1 browser E2E: blocked by local navigation policy from earlier work.
- PostgreSQL live server: not tested in this environment.
- Semantic hardware QA / founder research approval / SLC-002 write-back: not authorized.

## Immediate next action
Run the documented local-model trial on an environment where a model is present. If the model fails, save its actual failed output and evaluate against the five fixed questions. Do not reopen SDS architecture or build new validation frameworks.
