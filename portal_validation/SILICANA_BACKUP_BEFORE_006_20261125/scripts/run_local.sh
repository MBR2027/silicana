#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export SILICANA_MODE=internal
export PYTHONPATH=sds-core/src:services/api
python scripts/db_migrate.py
exec uvicorn app:app --app-dir services/api --host 127.0.0.1 --port 8765
