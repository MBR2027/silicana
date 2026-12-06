#!/usr/bin/env python3
"""PORTAL-DATA-003: isolated PostgreSQL integration/backup/restore acceptance.

Launches a disposable local PostgreSQL Docker container (not an external service).
Does not touch the platform's SQLite DB, canonical SDS, or any preexisting PG volume.
Requires local Docker daemon, and psycopg + FastAPI/SQLAlchemy dependencies in venv.
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
PARENT = ROOT / 'sds-core' / 'SW1_PARENT.json'
PROJECT = 'SILICANA-SW1-SINGLE-DIE'
SCOPE = 'SUBSYS:INGRESS'


def run(args, *, env=None, stdin=None, check=True):
    p = subprocess.run(args, cwd=ROOT, env=env, input=stdin, capture_output=True)
    if check and p.returncode:
        err = p.stderr.decode(errors='replace')[-1700:]
        raise RuntimeError(f"Command failed ({args[0]}): {err}")
    return p


def free_port():
    with socket.socket() as sock:
        sock.bind(('127.0.0.1', 0))
        return sock.getsockname()[1]


def api_request_subprocess(env, action, proposal_id=None):
    """Fresh Python process each time: no global TestClient or engine reuse."""
    script = r'''
import json,sys
from fastapi.testclient import TestClient
from app import app
c=TestClient(app)
action=sys.argv[1]
if action == 'create':
    s=c.get('/api/v1/projects/sw1/sds'); assert s.status_code==200,s.text
    req={'parent_engineering_digest':s.json()['engineering_digest'],
         'scope_id':'SUBSYS:INGRESS','field_path':'research.requirement_note',
         'proposed_value':'PORTAL-DATA-003 PostgreSQL isolated persistence validation',
         'rationale':'Independent backend storage acceptance; no SDS acceptance'}
    r=c.post('/api/v1/projects/sw1/proposals',json=req)
    assert r.status_code==201,r.text
    print(json.dumps({'proposal':r.json(),'parent_sha256':s.json()['file_sha256']}))
elif action == 'read':
    i=sys.argv[2]
    p=c.get('/api/v1/projects/sw1/proposals/'+i)
    e=c.get('/api/v1/projects/sw1/events')
    assert p.status_code==200,p.text
    assert e.status_code==200,e.text
    matching=[v for v in e.json() if v['proposal_id']==i]
    assert len(matching)==1,matching
    print(json.dumps({'proposal':p.json(),'events':matching}))
elif action == 'deny':
    s=c.get('/api/v1/projects/sw1/sds'); assert s.status_code==200,s.text
    req={'parent_engineering_digest':s.json()['engineering_digest'],
         'scope_id':'SUBSYS:INGRESS','field_path':'research.requirement_note',
         'proposed_value':'negative gate','rationale':'negative gate'}
    results={
      'authority': c.post('/api/v1/projects/sw1/proposals',json={**req,'field_path':'authorizations.dispatch'}).status_code,
      'stale': c.post('/api/v1/projects/sw1/proposals',json={**req,'parent_engineering_digest':'0'*64}).status_code,
      'forged': c.post('/api/v1/projects/sw1/proposals',json={**req,'status':'ACCEPTED'}).status_code,
    }
    assert results == {'authority':403,'stale':409,'forged':422}, results
    print(json.dumps(results))
else: raise ValueError(action)
'''
    cmd = [sys.executable, '-c', script, action]
    if proposal_id:
        cmd.append(proposal_id)
    p = run(cmd, env=env)
    return json.loads(p.stdout.decode().strip())


def docker(args, *, stdin=None, check=True):
    return run(['docker', *args], stdin=stdin, check=check)


def main():
    if not shutil.which('docker'):
        raise RuntimeError('DOCKER_NOT_FOUND: install/enable local Docker or request native-PostgreSQL runner; do not alter SQLite.')
    probe = docker(['info', '--format', '{{.ServerVersion}}'], check=False)
    if probe.returncode:
        raise RuntimeError('DOCKER_DAEMON_UNAVAILABLE: enable Docker engine before running the isolated PG gate.')
    # Isolate by new uniquely named --rm container; never use named volumes or docker compose down.
    name = f'silicana-pg003-{uuid4().hex[:12]}'
    password = secrets.token_urlsafe(24)
    port = free_port()
    evidence_dir = ROOT / 'evidence' / 'portal_data003'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    before = hashlib.sha256(PARENT.read_bytes()).hexdigest()
    started = False
    try:
        print('Starting isolated local PostgreSQL container...', flush=True)
        p = docker(['run', '-d', '--rm', '--name', name,
                    '-p', f'127.0.0.1:{port}:5432',
                    '-e', 'POSTGRES_USER=silicana_local',
                    '-e', 'POSTGRES_DB=silicana_p0',
                    '-e', f'POSTGRES_PASSWORD={password}',
                    '--tmpfs', '/var/lib/postgresql/data:rw,size=256m',
                    'postgres:16'])
        started = True
        env = os.environ.copy()
        # Localhost only, never a paid host. Secret excluded from outputs and artifacts.
        env['SILICANA_DB_URL'] = f'postgresql+psycopg://silicana_local:{password}@127.0.0.1:{port}/silicana_p0'
        env['SILICANA_MODE'] = 'internal'
        env['PYTHONPATH'] = os.pathsep.join((str(ROOT/'services/api'), str(ROOT/'sds-core/src')))
        for _ in range(100):
            ready = docker(['exec', name, 'pg_isready', '-q', '-U', 'silicana_local', '-d', 'silicana_p0'], check=False)
            if ready.returncode == 0:
                break
            time.sleep(.3)
        else:
            raise RuntimeError('POSTGRESQL_NOT_READY')

        migration = run([sys.executable, 'scripts/db_migrate.py'], env=env).stdout.decode().strip()
        assert migration == 'SCHEMA_V1_CREATED', migration
        assert run([sys.executable, 'scripts/db_migrate.py'], env=env).stdout.decode().strip() == 'SCHEMA_V1_ALREADY_CURRENT'
        first = api_request_subprocess(env, 'create')
        proposal_id = first['proposal']['id']
        assert first['proposal']['status'] == 'PROPOSED'
        assert first['proposal']['record']['authority'] == 'NONE'
        assert first['proposal']['record']['candidate_engineering_digest'] is None
        assert first['parent_sha256'] == before
        read = api_request_subprocess(env, 'read', proposal_id)
        assert read['proposal']['record_sha256'] == first['proposal']['record_sha256']
        api_request_subprocess(env, 'deny')
        print('PASS: PG schema migration, write, readback, audit and authority denial', flush=True)

        with tempfile.TemporaryDirectory(prefix='silicana_pg003_') as temp:
            dump_file = Path(temp)/'silicana_p0.dump'
            dump = docker(['exec', name, 'pg_dump', '-U', 'silicana_local', '-d', 'silicana_p0', '-Fc'])
            dump_file.write_bytes(dump.stdout)
            dump_sha = hashlib.sha256(dump_file.read_bytes()).hexdigest()
            # Restore into a NEW database. Never delete or overwrite the source.
            docker(['exec', name, 'createdb', '-U', 'silicana_local', 'silicana_recovery'])
            docker(['exec', '-i', name, 'pg_restore', '-U', 'silicana_local', '--no-owner',
                    '--no-acl', '-d', 'silicana_recovery'], stdin=dump_file.read_bytes())
            restore_env = env.copy()
            restore_env['SILICANA_DB_URL'] = env['SILICANA_DB_URL'].rsplit('/', 1)[0] + '/silicana_recovery'
            restored = api_request_subprocess(restore_env, 'read', proposal_id)
            assert restored == read, 'RESTORED_RECORD_MISMATCH'
            # Source and restored DB both retain integrity and original authority.
            assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == before, 'SDS_PARENT_CHANGED'
            report = {
                'gate': 'PORTAL-DATA-003',
                'result': 'PASS',
                'database': 'local-postgres-16-isolated-container',
                'schema_version': 1,
                'proposal_id': proposal_id,
                'record_sha256': first['proposal']['record_sha256'],
                'parent_file_sha256_before_and_after': before,
                'dump_sha256': dump_sha,
                'dump_bytes': dump_file.stat().st_size,
                'migration': migration,
                'verified': ['schema_v1_migration','idempotent_migration','proposal_commit',
                             'audit_event','new_process_readback','forbidden_authority_rejection',
                             'stale_pin_rejection','forged_acceptance_rejection',
                             'pg_dump_custom_format','restored_new_database_readback',
                             'original_parent_byte_integrity'],
                'customer_ready': False,
                'canonical_sds_authority': 'UNCHANGED',
                'note': 'Isolated disposable PG. No live founder data or external customer access tested.'
            }
            dest = evidence_dir/'portal_data003_acceptance.json'
            dest.write_text(json.dumps(report, indent=2) + '\n')
        print('PORTAL_DATA_003_PASS: PostgreSQL migration, persistence, audit, backup/restore, SDS unchanged')
        print('Evidence:', dest)
    finally:
        if started:
            docker(['rm', '-f', name], check=False)

if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'PORTAL_DATA_003_BLOCKED_OR_FAIL: {type(exc).__name__}: {exc}', file=sys.stderr)
        raise SystemExit(1)
