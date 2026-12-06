#!/usr/bin/env python3
"""Explicit schema v1 bootstrap. Does not load/modify canonical SDS content.

Supports local SQLite and PostgreSQL via SQLAlchemy; PostgreSQL requires psycopg.
A schema ledger prevents unreviewed automatic schema changes.
"""
import os, sys
from pathlib import Path
from sqlalchemy import text, inspect
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'services/api'))
sys.path.insert(0,str(ROOT/'sds-core/src'))
from app import engine, Base

def migrate():
    names=set(inspect(engine).get_table_names())
    if 'silicana_schema_version' in names:
        with engine.connect() as conn:
            version=conn.exec_driver_sql('SELECT version FROM silicana_schema_version').scalar_one()
        if version!=1:raise RuntimeError(f'Unsupported schema version {version}; no implicit upgrades')
        expected={'research_proposals','research_events','silicana_schema_version'}
        if not expected.issubset(names):raise RuntimeError(f'Broken schema; missing {sorted(expected-names)}')
        print('SCHEMA_V1_ALREADY_CURRENT')
        return
    if names & {'research_proposals','research_events'}:
        raise RuntimeError('Unversioned legacy schema present; migration must be planned, not silently stamped')
    # Initial schema creation ONLY in this explicitly invoked migration command.
    Base.metadata.create_all(engine)
    with engine.begin() as conn:
        conn.exec_driver_sql('CREATE TABLE silicana_schema_version (version INTEGER NOT NULL PRIMARY KEY)')
        conn.exec_driver_sql('INSERT INTO silicana_schema_version (version) VALUES (1)')
    print('SCHEMA_V1_CREATED')
if __name__=='__main__':migrate()
