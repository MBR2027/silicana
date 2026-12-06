#!/usr/bin/env bash
# SILICANA G5 field trial - never installs software, pulls models, or calls paid AI.
set -euo pipefail
cd "$(dirname "$0")/.."
export SILICANA_MODE=internal
export SILICANA_LOCAL_AI_ENABLED=1
export SILICANA_DB_URL="${SILICANA_DB_URL:-sqlite:///$PWD/db/g5_field_trial.sqlite3}"
if [[ -z "${SILICANA_OLLAMA_MODEL:-}" ]]; then
  echo 'ERROR: Set SILICANA_OLLAMA_MODEL to an already installed model name (see: ollama list)' >&2
  exit 2
fi
if [[ "${SILICANA_OLLAMA_URL:-http://127.0.0.1:11434/api/generate}" != 'http://127.0.0.1:11434/api/generate' ]]; then
  echo 'ERROR: only direct local Ollama endpoint is permitted for this field trial' >&2
  exit 2
fi
export SILICANA_OLLAMA_URL='http://127.0.0.1:11434/api/generate'
mkdir -p db evidence/g5_trials
export PYTHONPATH="scripts:sds-core/src:services/api"
echo 'G5 preflight: local-only provider probe'
python scripts/g5_trial.py --probe | tee evidence/g5_trials/probe.json
python - <<'PY'
from g5_trial import probe
p=probe()
if not (p['enabled'] and p['available'] and p['model']):
    raise SystemExit('STOP: configured local model is not available; no fallback to fixtures or paid APIs.')
PY
python scripts/g5_trial.py --run --output-dir evidence/g5_trials | tee evidence/g5_trials/last_run_stdout.json
