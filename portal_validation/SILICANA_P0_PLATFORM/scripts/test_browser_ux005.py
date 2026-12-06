"""PORTAL-UX-005: browser requirement -> schema-only SDS candidate; no approval.

Run: python scripts/test_browser_requirement_note.py
Requires the same dependencies as PORTAL-BROWSER-001. Isolated SQLite test fixture only.
"""
import hashlib
import json
import os
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.request import urlopen, Request

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'sds-core' / 'SW1_PARENT.json'
BEFORE = hashlib.sha256(PARENT.read_bytes()).hexdigest()
NOTE = 'PB003: Ingress latency requirement needs customer confirmation; no numeric target approved.'
RATIONALE = 'Founder-only intake test: capture unresolved system requirements without changing authoritative SDS.'
SCOPE = 'SUBSYS:INGRESS'


def freeport():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


def get_json(port, route):
    with urlopen(f'http://127.0.0.1:{port}{route}', timeout=5) as response:
        return json.load(response)


with tempfile.TemporaryDirectory(prefix='silicana_ux005_') as tmp:
    db = Path(tmp) / 'browser005.sqlite3'
    port = freeport()
    env = os.environ.copy()
    env.update(
        SILICANA_MODE='internal',
        SILICANA_DB_URL='sqlite:///' + str(db),
        PYTHONPATH=str(ROOT / 'services/api') + os.pathsep + str(ROOT / 'sds-core/src'),
    )
    subprocess.run([sys.executable, 'scripts/db_migrate.py'], env=env, cwd=ROOT,
                   check=True, capture_output=True)

    def launch():
        return subprocess.Popen(
            [sys.executable, '-m', 'uvicorn', 'app:app', '--app-dir', 'services/api',
             '--host', '127.0.0.1', '--port', str(port)],
            cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
        )

    def ready():
        for _ in range(70):
            try:
                if get_json(port, '/api/v1/health')['status'] == 'RESEARCH_ONLY':
                    return
            except Exception:
                time.sleep(.15)
        raise RuntimeError('API did not become ready')

    server = launch()
    try:
        ready()
        parent_digest = get_json(port, '/api/v1/projects/sw1/sds')['engineering_digest']
        with sync_playwright() as pw:
            browser = pw.chromium.launch(headless=True, args=['--no-sandbox'], **({'executable_path': os.environ['SILICANA_TEST_CHROMIUM']} if os.environ.get('SILICANA_TEST_CHROMIUM') else {}))
            page = browser.new_page(viewport={'width': 1400, 'height': 900})
            page.goto(f'http://127.0.0.1:{port}/', wait_until='domcontentloaded')
            page.get_by_text('SW-1 / Single Die').wait_for(timeout=15000)
            assert '26 real SDS nodes' in page.locator('body').inner_text()
            page.get_by_role('tab', name='Propose change').click()
            page.get_by_text('Research operation').locator('..').locator('select').select_option('research.requirement_note')
            page.get_by_text('Unapproved requirement note').locator('..').locator('textarea').fill(NOTE)
            page.get_by_text('Engineering rationale').locator('..').locator('textarea').fill(RATIONALE)
            page.get_by_text('Research note only', exact=False).wait_for()
            page.get_by_role('button', name='Validate and record proposal').click()
            page.get_by_text('Canonical SDS unchanged.', exact=False).wait_for(timeout=15000)
            page.get_by_text(NOTE, exact=True).wait_for(timeout=15000)
            assert page.locator('.proposal-row').count() == 1
            # Read API to verify browser submission was persisted with the right classification.
            proposals = get_json(port, '/api/v1/projects/sw1/proposals?scope_id=' + SCOPE)
            assert len(proposals) == 1, proposals
            recorded = proposals[0]
            assert recorded['status'] == 'PROPOSED'
            assert recorded['record']['field_path'] == 'research.requirement_note'
            assert recorded['record']['proposed_value'] == NOTE
            assert recorded['record']['rationale'] == RATIONALE
            assert recorded['record']['authority'] == 'NONE'
            assert recorded['record']['candidate_engineering_digest'] is None
            assert recorded['record']['validation_scope'] == 'RESEARCH_NOTE_ONLY_NOT_CANONICAL_SDS_AMENDMENT'
            pid = recorded['id']
            events = get_json(port, '/api/v1/projects/sw1/events?scope_id=' + SCOPE)
            assert len(events) == 1 and events[0]['proposal_id'] == pid
            # Founder explicitly prepares a separate schema-only SDS research candidate.
            page.get_by_role('button', name='Prepare research SDS candidate').click()
            page.get_by_text('See linked candidate under the source requirement.', exact=False).wait_for(timeout=15000)
            linked = page.locator(f'[data-source-note-id="{pid}"]')
            linked.get_by_text('Linked SDS research candidate', exact=False).wait_for(timeout=15000)
            assert linked.get_by_role('button', name='Prepare research SDS candidate').count() == 0
            assert linked.locator('[data-derived-candidate-id]').count() == 1
            candidates = get_json(port, '/api/v1/projects/sw1/proposals?scope_id=' + SCOPE)
            assert len(candidates) == 2, candidates
            materialized = next(p for p in candidates if p['record']['field_path']=='research.requirement_sds_candidate')
            assert materialized['status']=='PROPOSED'
            assert materialized['record']['semantic_qualification']=='NOT_PERFORMED'
            assert materialized['record']['authority']=='NONE'
            assert materialized['record']['candidate_snapshot_sha256']
            candidate_id = materialized['id']
            # Server-side replay remains idempotent even if a caller repeats POST.
            replay_request = Request(f'http://127.0.0.1:{port}/api/v1/projects/sw1/proposals/{pid}/sds-candidate', data=b'', method='POST')
            with urlopen(replay_request, timeout=10) as replay_response:
                replay = json.load(replay_response)
            assert replay['already_prepared'] is True and replay['id'] == candidate_id, replay
            assert len(get_json(port, '/api/v1/projects/sw1/proposals?scope_id=' + SCOPE)) == 2
            assert len(get_json(port, '/api/v1/projects/sw1/events?scope_id=' + SCOPE)) == 2
            events = get_json(port, '/api/v1/projects/sw1/events?scope_id=' + SCOPE)
            assert len(events)==2 and any(e['kind']=='RESEARCH_SDS_REQUIREMENT_CANDIDATE_PREPARED' for e in events)
            assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == BEFORE
            # Restart actual API process while preserving database.
            server.terminate()
            server.wait(timeout=8)
            server = launch()
            ready()
            page.reload(wait_until='domcontentloaded')
            page.get_by_text('SW-1 / Single Die').wait_for(timeout=15000)
            page.get_by_role('tab', name='Evidence history').click()
            page.locator('.proposal-row').first.wait_for(timeout=15000)
            assert page.locator('.proposal-row').count() == 2
            assert page.get_by_text('CANONICAL SCHEMA CHECK ONLY',exact=False).count() >= 1
            linked = page.locator(f'[data-source-note-id="{pid}"]')
            assert linked.locator('[data-derived-candidate-id]').count() == 1
            assert linked.get_by_role('button', name='Prepare research SDS candidate').count() == 0
            persisted = get_json(port, '/api/v1/projects/sw1/proposals/' + pid)
            assert persisted['record_sha256'] == recorded['record_sha256']
            assert persisted['record']['proposed_value'] == NOTE
            check = get_json(port, '/api/v1/projects/sw1/proposals/'+candidate_id)
            assert check['record_sha256']==materialized['record_sha256']
            assert check['record']['candidate_snapshot_sha256']==materialized['record']['candidate_snapshot_sha256']
            assert get_json(port, '/api/v1/projects/sw1/sds')['engineering_digest'] == parent_digest
            browser.close()
        assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == BEFORE
        print('PORTAL_UX_005_PASS: requirement note -> schema-checked SDS research candidate, persisted audit, restart/readback, parent unchanged; NOT SEMANTICALLY QUALIFIED')
    except Exception:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=8)
        print('SERVER_STDERR:', server.stderr.read().decode(errors='replace')[-2500:])
        raise
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=8)
