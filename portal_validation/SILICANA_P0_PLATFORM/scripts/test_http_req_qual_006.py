"""HTTP fallback acceptance: process restart/readback without a browser binary.

This does not substitute for the founder's real browser gate.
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
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'sds-core' / 'SW1_PARENT.json'
PARENT_BEFORE = hashlib.sha256(PARENT.read_bytes()).hexdigest()


def request_json(port, path, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(f'http://127.0.0.1:{port}{path}', data=body,
                      headers={'Content-Type': 'application/json'},
                      method='POST' if payload is not None else 'GET')
    with urlopen(request, timeout=10) as response:
        return json.load(response)


with tempfile.TemporaryDirectory(prefix='silicana_qual006_http_') as tmp:
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        port = sock.getsockname()[1]
    env = os.environ.copy()
    env.update(SILICANA_MODE='internal', SILICANA_DB_URL='sqlite:///' + str(Path(tmp) / 'smoke.sqlite3'),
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
                if request_json(port, '/api/v1/health')['status'] == 'RESEARCH_ONLY':
                    return
            except Exception:
                time.sleep(.15)
        raise RuntimeError('server not ready')

    server = launch()
    try:
        ready()
        sds = request_json(port, '/api/v1/projects/sw1/sds')
        note = request_json(port, '/api/v1/projects/sw1/proposals', {
            'parent_engineering_digest': sds['engineering_digest'],
            'scope_id': 'SUBSYS:INGRESS', 'field_path': 'research.requirement_note',
            'proposed_value': 'Ingress buffering shall preserve the ordering of accepted transactions under downstream backpressure, without loss or duplication.',
            'rationale': 'Test note; semantic boundaries unresolved.'})
        # Endpoints with empty POST bodies need an explicit HTTP POST, not GET.
        def empty_post(path):
            with urlopen(Request(f'http://127.0.0.1:{port}{path}', data=b'', method='POST'), timeout=10) as response:
                return json.load(response)

        candidate = empty_post(f"/api/v1/projects/sw1/proposals/{note['id']}/sds-candidate")
        report = empty_post(f"/api/v1/projects/sw1/proposals/{candidate['id']}/requirement-review")
        clarification = request_json(port, f"/api/v1/projects/sw1/proposals/{report['id']}/review-response", {
            'clarification_text': 'Customer to clarify acceptance handshake.'})
        assert report['record']['semantic_qualification'] == 'NOT_SEMANTICALLY_QUALIFIED'
        assert clarification['record']['authority'] == 'NONE'
        server.terminate()
        server.wait(timeout=8)
        server = launch()
        ready()
        assert request_json(port, f"/api/v1/projects/sw1/proposals/{report['id']}")['record_sha256'] == report['record_sha256']
        assert request_json(port, f"/api/v1/projects/sw1/proposals/{clarification['id']}")['record_sha256'] == clarification['record_sha256']
        assert empty_post(f"/api/v1/projects/sw1/proposals/{candidate['id']}/requirement-review")['already_prepared'] is True
        assert request_json(port, '/api/v1/projects/sw1/sds')['engineering_digest'] == sds['engineering_digest']
        assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == PARENT_BEFORE
        print('PORTAL_REQ_QUAL_006_HTTP_PASS: report/clarification persist across process restart; pinned SDS unchanged; NOT SEMANTICALLY QUALIFIED')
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
