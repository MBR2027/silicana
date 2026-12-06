#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
sha256sum -c SHA256_MANIFEST.txt
export CORE_ARCHIVE="$(realpath "$1")"
export PYTHONPATH="$PWD" PYTHONDONTWRITEBYTECODE=1
python -m pytest -v -s -p no:cacheprovider tests
