#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
echo '== Compile React TypeScript Studio =='
tsc -p apps/studio/tsconfig.json
node --check apps/studio/studio.js
echo '== Original SDS v0.5 regression =='
(cd sds-core && PYTHONPATH=src python -m unittest discover -s tests -p 'test_*.py' -q)
echo '== P0 connected Studio API regression =='
export PYTHONPATH="scripts:sds-core/src:services/api"
PYTHONPATH=scripts:sds-core/src:services/api python -m unittest discover -s services/api -p 'test_*.py' -v
