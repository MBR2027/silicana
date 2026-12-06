#!/usr/bin/env python3
"""Research-only canonical JSON backup / verified restore for proposal + event SQL records.
No customer credentials or product authority; offline CLI only. Restores must use an empty migrated DB.
"""
import argparse,hashlib,json,sys
from pathlib import Path
from sqlalchemy import select, func
from sqlalchemy.orm import Session
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'services/api'));sys.path.insert(0,str(ROOT/'sds-core/src'))
from app import engine, Proposal, Event, digest_obj, load_parent

def canon(x):return json.dumps(x,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def sha(x):return hashlib.sha256(x).hexdigest()
def serialize(session, model):
    items=[]
    for x in session.scalars(select(model).order_by(model.id)):
        content=json.loads(x.payload)
        if digest_obj(content)!=x.content_sha256:raise ValueError(f'TAMPERED_{model.__name__.upper()}:{x.id}')
        record={column.name: (getattr(x,column.name).isoformat() if column.name=='created_at' else getattr(x,column.name)) for column in model.__table__.columns if column.name!='payload'}
        record['payload']=content
        items.append(record)
    return items

def backup(path):
    parent,source_sha=load_parent()
    with Session(engine) as session:
        data={'format':'silicana-research-archive-v1','authority':'NONE', 'parent_sha256':source_sha,
              'parent_engineering_digest':parent['engineering_digest'],
              'proposals':serialize(session,Proposal),'events':serialize(session,Event)}
    envelope={'data':data,'sha256':sha(canon(data))}
    out=Path(path);out.parent.mkdir(parents=True,exist_ok=True)
    if out.exists():raise FileExistsError('Refusing to overwrite an existing archive')
    out.write_bytes(canon(envelope)+b'\n')
    print(f'EXPORTED {len(data["proposals"])} proposals, {len(data["events"])} events; sha256 {envelope["sha256"]}')

def restore(path):
    obj=json.loads(Path(path).read_bytes());data=obj['data']
    if data.get('format')!='silicana-research-archive-v1' or data.get('authority')!='NONE':raise ValueError('UNSUPPORTED_ARCHIVE')
    if sha(canon(data))!=obj['sha256']:raise ValueError('ARCHIVE_HASH_MISMATCH')
    parent,source_sha=load_parent()
    if data['parent_sha256']!=source_sha or data['parent_engineering_digest']!=parent['engineering_digest']:
        raise ValueError('PARENT_PIN_MISMATCH')
    expected={'proposals':Proposal,'events':Event}
    for key,model in expected.items():
        ids=set()
        for r in data[key]:
            if r['id'] in ids:raise ValueError('DUPLICATE_RECORD_ID')
            ids.add(r['id'])
            if r['content_sha256']!=digest_obj(r['payload']):raise ValueError('RECORD_HASH_MISMATCH')
            if r['tenant_id']!='FOUNDER_INTERNAL' or r['project_id']!=parent['project_id']:
                raise ValueError('UNEXPECTED_TENANT_OR_PROJECT')
            if model is Proposal and r['status'] not in ('PROPOSED','INVALID'):
                raise ValueError('UNAUTHORIZED_RECORD_STATUS')
            if model is Event and r['kind']!='RESEARCH_PROPOSAL_VALIDATED':
                raise ValueError('UNSUPPORTED_EVENT_KIND')
    proposal_ids={r['id'] for r in data['proposals']}
    if any(r['proposal_id'] not in proposal_ids for r in data['events']):raise ValueError('EVENT_PROPOSAL_MISSING')
    from datetime import datetime
    with Session(engine) as session:
        if session.scalar(select(func.count()).select_from(Proposal)) or session.scalar(select(func.count()).select_from(Event)):
            raise ValueError('RESTORE_TARGET_NOT_EMPTY')
        for key,model in expected.items():
            for record in data[key]:
                r=record.copy();r['payload']=json.dumps(r['payload'],sort_keys=True)
                r['created_at']=datetime.fromisoformat(r['created_at'])
                session.add(model(**r))
        session.commit()
    print(f'RESTORED {len(data["proposals"])} proposals, {len(data["events"])} events')

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['backup','restore']);parser.add_argument('path');args=parser.parse_args()
    (backup if args.action=='backup' else restore)(args.path)
