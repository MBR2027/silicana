#!/usr/bin/env python3
"""PORTAL-DATA-003 native Ubuntu PostgreSQL isolated acceptance.

Creates uniquely named temporary PostgreSQL role/source/recovery databases,
never uses or modifies preexisting databases. Cleans them up afterward.
Requires local PostgreSQL, sudo ability to run commands as postgres, and
psycopg + FastAPI/SQLAlchemy installed in the Python virtual environment.
Does not mutate SQLite or canonical SDS.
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


def pg_admin(sql: str):
    """PostgreSQL OS user, local socket; names/passwords are internally generated."""
    return run(['sudo', '-n', '-u', 'postgres', 'psql', '-X', '-q',
                '-v', 'ON_ERROR_STOP=1', '-d', 'postgres', '-f', '-'],
               stdin=sql.encode())


def pg_client(args, password: str, *, stdin=None):
    env = dict(os.environ, PGPASSWORD=password, PGHOST='127.0.0.1', PGPORT='5432')
    return run(args, env=env, stdin=stdin)


def main():
    required = ('psql', 'pg_dump', 'pg_restore', 'pg_isready', 'sudo')
    missing = [x for x in required if not shutil.which(x)]
    if missing:
        raise RuntimeError(f'POSTGRESQL_TOOLS_MISSING: {missing}')
    if run(['pg_isready', '-h', '127.0.0.1', '-p', '5432'], check=False).returncode:
        raise RuntimeError('NATIVE_POSTGRESQL_NOT_READY')
    if run(['sudo', '-n', '-u', 'postgres', 'true'], check=False).returncode:
        raise RuntimeError('SUDO_AUTH_NEEDED: first run sudo -v in this terminal, then retry')

    suffix = uuid4().hex[:12]
    role = 'sili03_' + suffix
    source_db = 'sili03_src_' + suffix
    restore_db = 'sili03_rst_' + suffix
    password = secrets.token_hex(20)
    evidence_dir = ROOT / 'evidence' / 'portal_data003'
    evidence_dir.mkdir(parents=True, exist_ok=True)
    before = hashlib.sha256(PARENT.read_bytes()).hexdigest()
    role_created = False
    try:
        print('Creating isolated local PostgreSQL test role and databases...', flush=True)
        # All SQL identifiers are generated from hardcoded prefixes plus uuid hex.
        # The generated secret is hex, so cannot escape its quoted SQL literal.
        pg_admin(f"CREATE ROLE {role} LOGIN PASSWORD '{password}';")
        role_created = True
        pg_admin(f'CREATE DATABASE {source_db} OWNER {role};')
        pg_admin(f'CREATE DATABASE {restore_db} OWNER {role};')

        env = os.environ.copy()
        env['SILICANA_DB_URL'] = (
            f'postgresql+psycopg://{role}:{password}@127.0.0.1:5432/{source_db}'
        )
        env['SILICANA_MODE'] = 'internal'
        env['PYTHONPATH'] = os.pathsep.join((str(ROOT/'services/api'), str(ROOT/'sds-core/src')))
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
        print('PASS: native PG migration, write/read, audit and authority denials', flush=True)

        with tempfile.TemporaryDirectory(prefix='silicana_native_pg003_') as temp:
            dump_file = Path(temp) / 'silicana_p0.dump'
            dump = pg_client(['pg_dump', '-U', role, '-d', source_db, '-Fc',
                              '--no-password'], password)
            dump_file.write_bytes(dump.stdout)
            dump_sha = hashlib.sha256(dump_file.read_bytes()).hexdigest()
            pg_client(['pg_restore', '-U', role, '-d', restore_db,
                       '--no-owner', '--no-acl', '--no-password'],
                      password, stdin=dump_file.read_bytes())
            restore_env = env.copy()
            restore_env['SILICANA_DB_URL'] = env['SILICANA_DB_URL'].rsplit('/', 1)[0] + '/' + restore_db
            restored = api_request_subprocess(restore_env, 'read', proposal_id)
            assert restored == read, 'RESTORED_RECORD_MISMATCH'
            assert hashlib.sha256(PARENT.read_bytes()).hexdigest() == before, 'SDS_PARENT_CHANGED'
            report = {
                'gate': 'PORTAL-DATA-003-NATIVE',
                'result': 'PASS',
                'database': 'local-native-postgresql-18-isolated-role-and-databases',
                'schema_version': 1,
                'proposal_id': proposal_id,
                'record_sha256': first['proposal']['record_sha256'],
                'parent_file_sha256_before_and_after': before,
                'dump_sha256': dump_sha,
                'dump_bytes': dump_file.stat().st_size,
                'migration': migration,
                'verified': ['schema_v1_migration', 'idempotent_migration',
                             'proposal_commit', 'audit_event', 'new_process_readback',
                             'forbidden_authority_rejection', 'stale_pin_rejection',
                             'forged_acceptance_rejection', 'pg_dump_custom_format',
                             'restored_new_database_readback',
                             'original_parent_byte_integrity'],
                'customer_ready': False,
                'canonical_sds_authority': 'UNCHANGED',
                'note': 'Temporary isolated native PG databases; original Studio data untouched.'
            }
            dest = evidence_dir / 'portal_data003_native_acceptance.json'
            dest.write_text(json.dumps(report, indent=2) + '\n')
        print('PORTAL_DATA_003_PASS: Native PostgreSQL migration, persistence, audit, backup/restore, SDS unchanged')
        print('Evidence:', dest)
    finally:
        if role_created:
            # Terminate active sessions only in the two uniquely created test DBs.
            # No commands target existing databases, global schemas or applications.
            for db in (restore_db, source_db):
                try:
                    pg_admin(f'DROP DATABASE IF EXISTS {db} WITH (FORCE);')
                except Exception as err:
                    print(f'CLEANUP_WARNING: {db}: {type(err).__name__}', file=sys.stderr)
            try:
                pg_admin(f'DROP ROLE IF EXISTS {role};')
            except Exception as err:
                print(f'CLEANUP_WARNING: {role}: {type(err).__name__}', file=sys.stderr)


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'PORTAL_DATA_003_BLOCKED_OR_FAIL: {type(exc).__name__}: {exc}', file=sys.stderr)
        raise SystemExit(1)
