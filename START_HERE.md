# SILICANA G5 — Supervised Chat-AI Two-Transaction Trial
Date: 2026-11-14

## Disposition
**SUPERVISED_AI_AUTHORED_INTEGRATION_PASS / AUTONOMOUS_LOCAL_INFERENCE_NOT_DEMONSTRATED / ENGINEERING_SEMANTICS_UNVERIFIED.**

A GPT-6 conversation assistant authored two new candidate JSON engineering proposals after inspecting the actual pinned SLC-001 slice contract. The candidate documents were imported through the existing G4 progressive API with `EXTERNAL_AGENT_UNVERIFIED` provenance and an explicit `GPT-6-chat-no-inference-api-trace` model label. This is NOT Ollama-generated output, an automatically orchestrated AI generation, authenticated API output, independent reviewer work, or AI model learning. The importer does not silently call a model; reproducibility of importing saved candidate files does NOT reproduce the original AI generation.

## Exact tested result
- Research parent engineering_digest: `b0d73491abb710e565d7a861a7f669c9a2a40fbeeb91b806cf657ee9bb3de26f`.
- Research parent file SHA-256: `6304789a0263af04118153f9ea8cc3d09eb0948b83e7ff4a8ca22ccaeedc40f7`.
- Stage 1: 32-beat conservative-full registered-read FIFO candidate. Exact candidate SHA-256: `4192e9e74ffd850b46054235f85f3d5d15351b0ec4eb585dabbd8a03bbd7f69e`.
- Stage 2: CSR/status behavioral proposal referencing exactly that upstream hash. SHA-256: `d98b20a913ccc75a324793aee5e923e5d8be500b1a17dc3671666e8f44fae27c`.
- Session: `69b2133e-3e43-4eaf-8aef-0fa004ef8f4e`; readback from a separate Python process PASS.
- 311/311 canonical SDS regression PASS and 29/29 Studio/API tests PASS.
- Research parent unchanged. No founder or other approval, write-back, RTL, or paid calls.

## Critical unresolved engineering risk
The chosen registered-read FIFO implementation needs explicit cycle-exact occupancy semantics when an output holding register is added. It must prove no duplication/loss, full throughput, conservative-full admission, correct CSR pre-edge snapshots and minimum latency. Current G4 validators only check bounded structure; this trial is NOT evidence these requirements are met. No cycle-exact executable reference model exists.

## Reproduce the existing transaction import
From `SILICANA_P0_PLATFORM`:
```
mkdir -p db
bash scripts/run_tests.sh
python scripts/g5_assistant_import_trial.py
```
This command **creates a new unreviewed session**, not a new LLM generation. The included local SQLite database also contains a successful historical session, which can be queried by ID via the existing FastAPI `TestClient` or API. Do not expose this internal database to customers.

## Next real capability experiment
Run `python scripts/g5_trial.py --probe` after installing Ollama and a suitable locally licensed model on the founder's computer. With an actual runtime/model, use the existing `--run` path to execute both model calls, capturing raw outputs and source pins. Compare quality with this assistant-authored baseline using fixed review criteria. Do not expand validation infrastructure unless a material unsafe contradiction is discovered. A failing model is evidence and should be recorded, not quietly corrected by fixtures.

## Remaining gates
- Autonomous real local-model inference: BLOCKED_NO_LOCAL_MODEL here.
- Independent engineering semantic QA: NOT_PERFORMED.
- Learning or capability improvement: NOT_DEMONSTRATED.
- Browser navigation and live PostgreSQL: not tested in this turn.
- Founder research acceptance and SLC-002 write-back: NOT AUTHORIZED.

Preserve canonical SDS v0.5, G1/G2, SLC-002, and decisions A-F. This checkpoint is additive only.
