"""PORTAL-REQ-QUAL-006 browser -> advisory persistence -> restart/readback.

Uses a temporary SQLite datastore and local browser; never the founder's live DB.
Requires installed Playwright Chromium (or SILICANA_TEST_CHROMIUM override).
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
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'sds-core' / 'SW1_PARENT.json'
ORIGINAL_SHA = hashlib.sha256(PARENT.read_bytes()).hexdigest()
SCOPE = 'SUBSYS:INGRESS'
NOTE = 'Ingress buffering shall preserve the ordering of accepted transactions under downstream backpressure, without loss or duplication.'
RATIONALE = 'Research intake: customer must clarify acceptance boundary, reset, interfaces, and verification criteria.'
CLARIFICATION = 'Clarify whether acceptance means ingress valid AND ready; customer confirmation is still required.'


def open_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def get_json(port, route):
    with urlopen(f'http://127.0.0.1:{port}{route}', timeout=5) as response:
        return json.load(response)


with tempfile.TemporaryDirectory(prefix='silicana_req_qual_006_') as tmp:
    port = open_port()
    env = os.environ.copy()
    env.update(SILICANA_MODE='internal', SILICANA_DB_URL='sqlite:///' + str(Path(tmp) / 'review.sqlite3'),
               PYTHONPATH=str(ROOT / 'services/api') + os.pathsep + str(ROOT / 'sds-core/src'))
    subprocess.run([sys.executable, 'scripts/db_migrate.py'], cwd=ROOT, env=env,
                   check=True, capture_output=True)

    def launch():
        return subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app:app',
                                 '--app-dir', 'services/api', '--host', '127.0.0.1', '--port', str(port)],
                                cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)

    def ready():
        for _ in range(90):
            try:
                if get_json(port, '/api/v1/health')['status'] == 'RESEARCH_ONLY':
                    return
            except Exception:
                time.sleep(.15)
        raise RuntimeError('Research API failed to start')

    server = launch()
    try:
        ready()
        original_sds = get_json(port, '/api/v1/projects/sw1/sds')
        with sync_playwright() as pw:
            kw = {'executable_path': os.environ['SILICANA_TEST_CHROMIUM']} if os.environ.get('SILICANA_TEST_CHROMIUM') else {}
            browser = pw.chromium.launch(headless=True, args=['--no-sandbox'], **kw)
            page = browser.new_page(viewport={'width': 1400, 'height': 900})
            page.goto(f'http://127.0.0.1:{port}/', wait_until='domcontentloaded')
            page.get_by_text('SW-1 / Single Die').wait_for(timeout=15000)
            page.get_by_role('tab', name='Propose change').click()
            page.get_by_text('Research operation').locator('..').locator('select').select_option('research.requirement_note')
            page.get_by_text('Unapproved requirement note').locator('..').locator('textarea').fill(NOTE)
            page.get_by_text('Engineering rationale').locator('..').locator('textarea').fill(RATIONALE)
            page.get_by_role('button', name='Validate and record proposal').click()
            page.get_by_text('Canonical SDS unchanged.', exact=False).wait_for(timeout=15000)
            page.get_by_role('button', name='Prepare research SDS candidate').click()
            page.get_by_text('No semantic qualification, approval or parent modification.', exact=False).wait_for(timeout=15000)
            page.get_by_role('button', name='Run advisory requirement review').click()
            page.get_by_text('Findings require human clarification', exact=False).wait_for(timeout=15000)
            report_card = page.locator('[data-qualification-report-id]')
            report_card.wait_for(timeout=15000)
            report_card.get_by_text('NOT SEMANTICALLY QUALIFIED').wait_for()
            assert report_card.locator('[data-finding-key]').count() == 9
            assert report_card.get_by_text('acceptance boundary', exact=False).count() >= 1

            proposals = get_json(port, '/api/v1/projects/sw1/proposals?scope_id=' + SCOPE)
            assert len(proposals) == 3, proposals
            source = next(x for x in proposals if x['record']['field_path'] == 'research.requirement_note')
            candidate = next(x for x in proposals if x['record']['field_path'] == 'research.requirement_sds_candidate')
            report = next(x for x in proposals if x['record']['field_path'] == 'research.requirement_qualification_report')
            assert report['record']['candidate_id'] == candidate['id']
            assert report['record']['source_note_id'] == source['id']
            assert report['record']['semantic_qualification'] == 'NOT_SEMANTICALLY_QUALIFIED'
            assert report['record']['authority'] == 'NONE'
            assert get_json(port, '/api/v1/projects/sw1/sds')['engineering_digest'] == original_sds['engineering_digest']

            report_card.locator('textarea').fill(CLARIFICATION)
            report_card.get_by_role('button', name='Record scoped clarification (no approval)').click()
            page.get_by_text('recorded as advisory evidence only', exact=False).wait_for(timeout=15000)
            report_card.get_by_text('Advisory response', exact=False).wait_for(timeout=15000)
            proposals = get_json(port, '/api/v1/projects/sw1/proposals?scope_id=' + SCOPE)
            assert len(proposals) == 4
            response = next(x for x in proposals if x['record']['field_path'] == 'research.requirement_review_response')
            assert response['record']['report_id'] == report['id']
            assert response['record']['authority'] == 'NONE'

            server.terminate()
            server.wait(timeout=8)
            server = launch()
            ready()
            page.reload(wait_until='domcontentloaded')
            page.get_by_text('SW-1 / Single Die').wait_for(timeout=15000)
            page.get_by_role('tab', name='Evidence history').click()
            report_card = page.locator(f'[data-qualification-report-id="{report["id"]}"]')
            report_card.wait_for(timeout=15000)
            report_card.get_by_text('Advisory response', exact=False).wait_for(timeout=15000)
            assert page.get_by_role('button', name='Run advisory requirement review').count() == 0
            assert get_json(port, '/api/v1/projects/sw1/proposals/' + report['id'])['record_sha256'] == report['record_sha256']
            assert get_json(port, '/api/v1/projects/sw1/proposals/' + response['id'])['record_sha256'] == response['record_sha256']
            assert get_json(port, '/api/v1/projects/sw1/sds')['engineering_digest'] == original_sds['engineering_digest']
            browser.close()
        assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == ORIGINAL_SHA
        print('PORTAL_REQ_QUAL_006_BROWSER_PASS: advisory report and clarification persisted, restart/readback, SDS unchanged; NOT QUALIFIED')
    except Exception:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=8)
        print('SERVER_STDERR:', server.stderr.read().decode(errors='replace')[-3000:])
        raise
    finally:
        if server.poll() is None:
            server.terminate()
            server.wait(timeout=8)
