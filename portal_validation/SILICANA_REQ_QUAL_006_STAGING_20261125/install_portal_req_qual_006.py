#!/usr/bin/env python3
"""Fail-closed, source-only PORTAL-REQ-QUAL-006 overlay.

Run with CWD set to the founder's existing SILICANA_P0_PLATFORM root.
Never overwrites canonical SDS, database, evidence or private configurations.
"""
from __future__ import annotations

import datetime
import hashlib
import shutil
import sys
import zipfile
from pathlib import Path


BASELINE = {
    'services/api/app.py': 'c3e9a32467140832585a2c1abfb3ad4056e285326db565c4059d985854988a9e',
    'apps/studio/src/studio.ts': 'c48179abeee8f6674d7df257cdb61f92453e7ad8c32cf45c09f64431d267306e',
    'apps/studio/studio.js': 'b8212990054d14932020f077845c1e0db30e7f07cfcb86a250ac9adbd027b87e',
}
PARENT_SHA256 = '6304789a0263af04118153f9ea8cc3d09eb0948b83e7ff4a8ca22ccaeedc40f7'
PATCH = {
    'services/api/app.py': 'ebaab125854ae5113f6f68dbdd95b61c3b1426b160a0b74b7a3f13a9adfb7353',
    'services/api/ingress_review.py': '9fb11598e50ae65d061619e7265f995b80a655acae1e2fa7fe30b82e9b23fbcf',
    'apps/studio/src/studio.ts': 'd1697b194200bc126f2c811572172e293f1bee6894bf2f282e96b90fd45ce79c',
    'apps/studio/studio.js': 'a62703d5e33157af8d394d0445052a8126cfadde57f7ab01e3338991f7605377',
    'services/api/test_requirement_qualification.py': '7b9575e8680fd944eb937d4d75155fb80151ebdf1508be2237edb1c3a3396835',
    'scripts/test_browser_req_qual_006.py': '88e2fefb4c05efa747767cf835b6fdeeaf5f8da3e248874282021e3b0b2f7947',
    'scripts/test_http_req_qual_006.py': '0985fb59c716cd47b65ac7666db8e900706a4dee78476ca57f185356fddbda02',
    'docs/checkpoints/PORTAL_REQ_QUAL_006_2026-11-25.md': '84bb203bd84c3ef054a9860c90bc618734ffe4699e2ebd6ef0849467586081c0',
    'START_HERE_REQ_QUAL_006.md': 'f11c13f2d7aad6c3c749258e9e23c4cf2de4d1b6946d26f289ee681a815fd1a8',
}


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit('Usage: python3 install_portal_req_qual_006.py /path/to/SILICANA_PORTAL_REQ_QUAL_006.zip')
    root = Path.cwd()
    parent = root / 'sds-core/SW1_PARENT.json'
    if not parent.is_file():
        raise SystemExit('RUN_FROM_EXISTING_SILICANA_P0_PLATFORM_ROOT; no changes made')
    if sha256(parent.read_bytes()) != PARENT_SHA256:
        raise SystemExit('CANONICAL_PARENT_PIN_MISMATCH; no changes made. Request source reconciliation.')

    for relative, expected in BASELINE.items():
        target = root / relative
        if not target.is_file() or sha256(target.read_bytes()) != expected:
            raise SystemExit(f'BASELINE_MISMATCH:{relative}; no changes made. Request reconciliation, do not force-copy.')

    new_paths = set(PATCH) - set(BASELINE)
    for relative in new_paths:
        target = root / relative
        if target.exists() or target.is_symlink():
            raise SystemExit(f'NEW_FILE_ALREADY_EXISTS:{relative}; no changes made. Resolve manually.')

    with zipfile.ZipFile(Path(sys.argv[1])) as archive:
        blobs: dict[str, bytes] = {}
        for relative, expected in PATCH.items():
            if relative not in archive.namelist():
                raise SystemExit(f'MISSING_ARCHIVE_FILE:{relative}; no changes made')
            blob = archive.read(relative)
            if sha256(blob) != expected:
                raise SystemExit(f'PATCH_CONTENT_MISMATCH:{relative}; no changes made')
            blobs[relative] = blob

    stamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')
    backup = root / 'local_code_backups' / ('PORTAL_REQ_QUAL_006_' + stamp)
    for relative in BASELINE:
        destination = backup / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / relative, destination)

    modified: list[str] = []
    try:
        for relative, blob in blobs.items():
            target = root / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            temporary = target.with_name(target.name + '.req_qual_006_new')
            if temporary.exists():
                raise RuntimeError(f'TEMPORARY_TARGET_EXISTS:{relative}')
            temporary.write_bytes(blob)
            temporary.replace(target)
            modified.append(relative)
            if sha256(target.read_bytes()) != PATCH[relative]:
                raise RuntimeError(f'POST_WRITE_VERIFICATION_FAILED:{relative}')
    except Exception as exc:
        for relative in reversed(modified):
            target = root / relative
            if relative in BASELINE:
                shutil.copy2(backup / relative, target)
            else:
                target.unlink(missing_ok=True)
        raise SystemExit(f'INSTALL_ABORTED_ROLLBACK_ATTEMPTED:{exc}; backup retained at {backup}') from exc

    print('PORTAL_REQ_QUAL_006_SOURCE_INSTALLED: research advisory only, WSL browser acceptance pending')
    print('Code backup:', backup)
    print('Canonical SDS, database, evidence and private configurations untouched.')
    print('Next: python scripts/test_browser_req_qual_006.py')


if __name__ == '__main__':
    main()
