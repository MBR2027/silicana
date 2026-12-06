# SILICANA G5 — Real local inference field trial

## Objective and scope
Run **one** real, two-stage local-model attempt against the existing SW-1 research SDS: (1) buffering architecture; (2) dependent CSR/status elaboration. No redesign, mock model or fixture substitution. Preserve actual raw responses even if validation fails.

**Not yet demonstrated:** actual local inference, independent hardware semantics, AI learning, founder acceptance, governed SDS write-back or production authorization.

## Preconditions on the founder-controlled Windows/WSL or Linux computer
1. Extract this release; work inside `SILICANA_P0_PLATFORM`.
2. Install Python 3.11+ and Python dependencies with `python -m pip install -r services/api/requirements.txt`. `node`/`tsc` are needed only if recompiling UI, not for the G5 trial.
3. Install Ollama using its official distribution and start its **local** service. Download one appropriately licensed model using `ollama pull <MODEL>`; inspect `ollama list`. Model storage, RAM and CPU/GPU consumption are borne locally; use a model suitable for available hardware.
4. From your shell, set `SILICANA_OLLAMA_MODEL` to the **exact** installed model identifier, including tag. Example: `export SILICANA_OLLAMA_MODEL='your-model:tag'`.
5. The gateway must connect to `127.0.0.1:11434`. WSL and Windows service network configurations may require the model runtime to run in the same WSL environment.

## Run
```
cd SILICANA_P0_PLATFORM
bash scripts/run_g5_on_local_machine.sh
```
The script probes first; if Ollama or model is absent, it exits **without creating a research session or invoking any cloud API**. It uses a dedicated G5 SQLite database and does not connect to a production backend. It does not install, download or purchase anything.

## Evidence to inspect and return
- `evidence/g5_trials/probe.json`
- `evidence/g5_trials/last_run_stdout.json`
- `evidence/g5_trials/g5_<sessionid>.json`
- `evidence/g5_trials/g5_<sessionid>_buffering_raw.json` and `_csr_status_raw.json` **when produced**
- If the model fails after stage 1, that stage's raw response is still preserved; that is valid failure evidence.

Raw prompt packets and model responses may contain proprietary research details. Keep them private. Do not send them to public analysis services.

## Bounded acceptance rubric
1. Did the model actually generate output through a live local inference call? Include exact model name and raw outputs.
2. Did both stages produce structurally acceptable proposals without human edits or canned substitutions?
3. Did the second proposal use the accepted first-stage digest and correctly reconcile FIFO occupancy and CSR/status dependencies?
4. Independently: are reset, backpressure, no-loss/no-duplication, ordering, throughput/latency and CSR observations coherent? A structural pass is NOT proof.
5. Did the canonical SDS remain unchanged? Are all records explicitly unreviewed and unauthorized?

Stop after the first run and review the evidence; do not repeatedly repair prompts or validators to manufacture success. Failures and inconclusive outcomes remain evidence. No SaaS subscription, paid AI API or external service is necessary.
