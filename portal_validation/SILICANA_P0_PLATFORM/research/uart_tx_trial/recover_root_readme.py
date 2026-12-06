#!/usr/bin/env python3
"""Opt-in recovery for a ZIP packaging error, with strict overwrite guards."""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path
import shutil


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
TARGET = ROOT / 'README.md'
BAD = HERE / 'README.md'
ORIGINAL = HERE / 'ROOT_README_2026_11_14_RECOVERY.md'


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--restore', action='store_true',
                        help='Restore Nov 14 README only if root still exactly matches the bad ZIP')
    args = parser.parse_args()
    if not all(p.is_file() for p in (TARGET, BAD, ORIGINAL)):
        raise SystemExit('BLOCKED: expected recovery files not found')
    if sha(TARGET) != sha(BAD):
        print('Root README does not match the accidentally extracted trial README.')
        print('No modification made: inspect your current README before recovering.')
        return 2
    print('Confirmed: project-root README matches trial README from bad ZIP.')
    print('Available baseline: November 14, 2026 README from the original platform archive.')
    if not args.restore:
        print('Read-only check complete; add --restore if that baseline is correct.')
        return 0
    backup = HERE / 'README_bad_zip_copy.md'
    if backup.exists():
        raise SystemExit('BLOCKED: recovery backup name already exists')
    shutil.copy2(TARGET, backup)
    shutil.copy2(ORIGINAL, TARGET)
    print('Restored project README from original Nov 14 archive.')
    print('Previously overwritten trial README retained at:', backup)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
