"""P0 research-only Studio adapter. Never writes the canonical SDS."""
from __future__ import annotations
import copy
import hashlib
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from typing import Any

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import create_engine, Column, String, Text, DateTime, ForeignKey, select, inspect
from sqlalchemy.orm import DeclarativeBase, Session

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "sds-core" / "src"))
from engineering import engineering_digest  # canonical SDS unchanged
from unified_sds import validate as canonical_validate  # canonical SDS unchanged
from ingress_review import build_ingress_advisory  # advisory questions, not a new SDS validator

PARENT = ROOT / "sds-core" / "SW1_PARENT.json"
DB_URL = os.environ.get("SILICANA_DB_URL", f"sqlite:///{ROOT / 'db' / 'silicana_p0.sqlite3'}")
# No external bindings until tenant security and employment/IP reviews.
if os.environ.get("SILICANA_MODE", "internal") != "internal":
    raise RuntimeError("P0 runs in internal mode only")
engine = create_engine(DB_URL, connect_args={"check_same_thread":False} if DB_URL.startswith('sqlite:') else {}, pool_pre_ping=True)

class Base(DeclarativeBase): pass
class Proposal(Base):
    __tablename__ = 'research_proposals'
    id = Column(String(36), primary_key=True)
    tenant_id = Column(String(64), nullable=False)
    project_id = Column(String(128), nullable=False)
    scope_id = Column(String(128), nullable=False)
    parent_digest = Column(String(64), nullable=False)
    parent_file_sha256 = Column(String(64), nullable=False)
    field_path = Column(String(255), nullable=False)
    status = Column(String(16), nullable=False)
    payload = Column(Text, nullable=False)
    content_sha256 = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
class Event(Base):
    __tablename__ = 'research_events'
    id = Column(String(36), primary_key=True)
    proposal_id = Column(String(36), nullable=True)
    tenant_id = Column(String(64), nullable=False)
    project_id = Column(String(128), nullable=False)
    scope_id = Column(String(128), nullable=False)
    kind = Column(String(64), nullable=False)
    payload = Column(Text, nullable=False)
    content_sha256 = Column(String(64), nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
# Schema creation is a separate, explicit deployment step. Never mutate schema on import.
# See scripts/db_migrate.py and migration ledger `silicana_schema_version`.

def require_migrated_schema():
    try:
        with engine.connect() as connection:
            # Check the schema version before processing even a read request.
            version = connection.exec_driver_sql("SELECT version FROM silicana_schema_version").scalar_one()
            if version != 1:
                raise RuntimeError(f"UNKNOWN_SCHEMA_VERSION:{version}")
    except Exception as exc:
        raise HTTPException(503, detail=f"DATABASE_NOT_MIGRATED:{type(exc).__name__}") from exc

app = FastAPI(title="SILICANA Product Definition Studio P0", version="0.1.0", docs_url="/api/docs")

def digest_obj(x: Any):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',', ':'),ensure_ascii=False).encode()).hexdigest()
def now(): return datetime.now(timezone.utc)
def load_parent():
    original=PARENT.read_bytes()
    parent=json.loads(original)
    if parent.get('engineering_digest') != engineering_digest(parent):
        raise HTTPException(409, detail='CANONICAL_PARENT_DIGEST_MISMATCH')
    if parent.get('project_id') != 'SILICANA-SW1-SINGLE-DIE' or parent.get('maturity') != 'EXPLORATION' or any(parent.get('authorizations',{}).values()):
        raise HTTPException(409, detail='UNEXPECTED_PARENT_AUTHORITY_OR_IDENTITY')
    problems=[x for x in canonical_validate(parent) if x.get('severity') == 'ERROR']
    if problems: raise HTTPException(409, detail={'code':'CANONICAL_PARENT_SCHEMA_INVALID','issues':problems})
    return parent, hashlib.sha256(original).hexdigest()

class CandidateRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    parent_engineering_digest: str
    scope_id: str
    field_path: str
    proposed_value: str = Field(min_length=1,max_length=2000)
    rationale: str = Field(min_length=1,max_length=2000)

class QualificationResponseRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    clarification_text: str = Field(min_length=1,max_length=2000)

def verified_research_record(session: Session, record_id: str, expected_path: str, parent: dict, parent_sha: str) -> tuple[Proposal, dict]:
    """Read an existing research record without granting any authority."""
    proposal = session.get(Proposal, record_id)
    if not proposal or proposal.project_id != parent['project_id'] or proposal.tenant_id != 'FOUNDER_INTERNAL':
        raise HTTPException(404, 'UNKNOWN_RESEARCH_RECORD')
    if proposal.field_path != expected_path or proposal.status != 'PROPOSED':
        raise HTTPException(422, 'WRONG_RESEARCH_RECORD_TYPE_OR_STATUS')
    try:
        data = json.loads(proposal.payload)
    except (TypeError, ValueError) as exc:
        raise HTTPException(409, 'STORED_RECORD_TAMPERED') from exc
    if digest_obj(data) != proposal.content_sha256:
        raise HTTPException(409, 'STORED_RECORD_TAMPERED')
    if proposal.parent_digest != parent['engineering_digest'] or proposal.parent_file_sha256 != parent_sha:
        raise HTTPException(409, 'STALE_RESEARCH_RECORD_PARENT')
    if data.get('authority') != 'NONE':
        raise HTTPException(409, 'UNEXPECTED_RESEARCH_AUTHORITY')
    return proposal, data

@app.get('/api/v1/projects/sw1/sds')
def get_sds():
    require_migrated_schema()
    parent,source_sha=load_parent()
    return {'project_id':parent['project_id'],'schema_version':parent['schema_version'],'revision':parent['revision'],
            'engineering_digest':parent['engineering_digest'],'file_sha256':source_sha,
            'maturity':parent['maturity'],'authorizations':parent['authorizations'],
            'nodes':parent['nodes'],'edges':parent['edges'],
            'warning':'RESEARCH_EXPLORATION_ONLY_NOT_CUSTOMER_APPROVED'}

@app.get('/api/v1/projects/sw1/scopes/{scope_id:path}')
def get_scope(scope_id:str):
    require_migrated_schema()
    parent,_=load_parent()
    nodes=[n for n in parent['nodes'] if n['id']==scope_id]
    if not nodes: raise HTTPException(404,'UNKNOWN_SCOPE')
    edges=[e for e in parent['edges'] if e.get('src')==scope_id or e.get('dst')==scope_id]
    connected={scope_id}|{e.get('src') for e in edges}|{e.get('dst') for e in edges}
    return {'scope_id':scope_id,'nodes':[n for n in parent['nodes'] if n['id'] in connected], 'edges':edges,
            'note':'Immediate graph neighborhood only; not an implementation-ready closure'}

@app.post('/api/v1/projects/sw1/proposals',status_code=201)
def create_proposal(request:CandidateRequest):
    require_migrated_schema()
    parent,source_sha=load_parent()
    if request.parent_engineering_digest!=parent['engineering_digest']:
        raise HTTPException(409,'STALE_PARENT_PIN')
    matches=[n for n in parent['nodes'] if n['id']==request.scope_id]
    if not matches: raise HTTPException(404,'UNKNOWN_SCOPE')
    # Only two explicit, research-only operations are allowed.
    # Requirement notes are stored as advisory candidate records, NOT as a
    # fabricated canonical SDS field, accepted product intent, or write-back.
    if request.field_path not in ('node.name', 'research.requirement_note'):
        raise HTTPException(403,'FORBIDDEN_FIELD_PATH')
    if request.field_path == 'node.name' and len(request.proposed_value) > 256:
        raise HTTPException(422,'NODE_NAME_TOO_LONG')
    if request.field_path == 'research.requirement_note':
        record={
            'scope_id':request.scope_id,'field_path':request.field_path,
            'old_value':None,'proposed_value':request.proposed_value,
            'rationale':request.rationale,'candidate_engineering_digest':None,
            'validation_issues':[],
            'validation_scope':'RESEARCH_NOTE_ONLY_NOT_CANONICAL_SDS_AMENDMENT',
            'actor':'FOUNDER_LOCAL','authority':'NONE',
            'independent_review':'NOT_PERFORMED'
        }
        valid=True
    else:
        before=matches[0]['name']
        candidate=copy.deepcopy(parent)
        next(n for n in candidate['nodes'] if n['id']==request.scope_id)['name']=request.proposed_value
        candidate['engineering_digest']=engineering_digest(candidate)
        issues=canonical_validate(candidate)
        valid=not any(i.get('severity')=='ERROR' for i in issues)
        record={'scope_id':request.scope_id,'field_path':request.field_path,'old_value':before,
                'proposed_value':request.proposed_value,'rationale':request.rationale,
                'candidate_engineering_digest':candidate['engineering_digest'], 'validation_issues':issues,
                'validation_scope':'CANONICAL_SDS_CANDIDATE_COPY',
                'actor':'FOUNDER_LOCAL', 'authority':'NONE', 'independent_review':'NOT_PERFORMED'}
    record_sha=digest_obj(record)
    pid=str(uuid4()); event_id=str(uuid4()); t=now()
    status='PROPOSED' if valid else 'INVALID'
    with Session(engine) as session:
        session.add(Proposal(id=pid,tenant_id='FOUNDER_INTERNAL',project_id=parent['project_id'],scope_id=request.scope_id,
            parent_digest=parent['engineering_digest'],parent_file_sha256=source_sha,field_path=request.field_path,
            status=status,payload=json.dumps(record,sort_keys=True),content_sha256=record_sha,created_at=t))
        audit={'proposal_id':pid,'status':status,'parent_sha256':source_sha,'record_sha256':record_sha}
        session.add(Event(id=event_id,proposal_id=pid,tenant_id='FOUNDER_INTERNAL',project_id=parent['project_id'],scope_id=request.scope_id,
            kind='RESEARCH_PROPOSAL_VALIDATED',payload=json.dumps(audit,sort_keys=True),content_sha256=digest_obj(audit),created_at=t))
        session.commit()
    return {'id':pid,'event_id':event_id,'status':status,'record_sha256':record_sha,'record':record}

@app.post('/api/v1/projects/sw1/proposals/{proposal_id}/sds-candidate', status_code=201)
def prepare_requirement_sds_candidate(proposal_id: str):
    """Materialize a schema-checked, NON-AUTHORITATIVE SDS research snapshot.

    No semantic qualification, human approval, source SDS mutation or dispatch.
    This is explicitly not a generic approval/promotion workflow.
    """
    require_migrated_schema()
    parent, parent_sha = load_parent()
    with Session(engine) as session:
        source = session.get(Proposal, proposal_id)
        if not source or source.project_id != parent['project_id'] or source.tenant_id != 'FOUNDER_INTERNAL':
            raise HTTPException(404, 'UNKNOWN_RESEARCH_NOTE')
        if source.field_path != 'research.requirement_note' or source.status != 'PROPOSED':
            raise HTTPException(422, 'RESEARCH_REQUIREMENT_NOTE_REQUIRED')
        note = json.loads(source.payload)
        if digest_obj(note) != source.content_sha256:
            raise HTTPException(409, 'STORED_RECORD_TAMPERED')
        if source.parent_digest != parent['engineering_digest'] or source.parent_file_sha256 != parent_sha:
            raise HTTPException(409, 'STALE_RESEARCH_NOTE_PARENT')
        if not any(n['id'] == source.scope_id for n in parent['nodes']):
            raise HTTPException(409, 'RESEARCH_NOTE_SCOPE_MISSING')
        # Idempotence: do not create multiple alternate candidates from one source note.
        prepared = session.scalars(select(Proposal).where(
            Proposal.project_id == parent['project_id'],
            Proposal.tenant_id == 'FOUNDER_INTERNAL',
            Proposal.field_path == 'research.requirement_sds_candidate')).all()
        for item in prepared:
            rec = json.loads(item.payload)
            if digest_obj(rec) != item.content_sha256:
                raise HTTPException(409, 'STORED_RECORD_TAMPERED')
            if rec.get('source_proposal_id') == proposal_id:
                return {'id': item.id, 'status': item.status, 'record_sha256': item.content_sha256,
                        'record': rec, 'already_prepared': True}

        candidate = copy.deepcopy(parent)
        requirement_id = 'REQ:RESEARCH:' + proposal_id
        edge_id = 'EDGE:RESEARCH:' + proposal_id
        candidate['nodes'].append({
            'id': requirement_id,
            'kind': 'REQUIREMENT',
            'name': note['proposed_value'],
            'status': 'CANDIDATE',
            'origin': 'ENGINEERING_PROPOSAL',
            'source_refs': [],
            'source_line': None,
            'data': {'research_source_proposal_id': proposal_id,
                     'research_source_record_sha256': source.content_sha256,
                     'rationale': note['rationale'],
                     'qualification': 'SCHEMA_ONLY_NOT_SEMANTICALLY_QUALIFIED'}
        })
        candidate['edges'].append({
            'id': edge_id, 'kind': 'RELATED_TO', 'src': requirement_id,
            'dst': source.scope_id, 'source_refs': [], 'source_line': None,
            'data': {'relationship': 'PROPOSED_REQUIREMENT_SCOPE',
                     'source_proposal_id': proposal_id}
        })
        candidate['engineering_digest'] = engineering_digest(candidate)
        issues = canonical_validate(candidate)
        errors = [x for x in issues if x.get('severity') == 'ERROR']
        status = 'INVALID' if errors else 'PROPOSED'
        record = {
            'scope_id': source.scope_id,
            'field_path': 'research.requirement_sds_candidate',
            'source_proposal_id': proposal_id,
            'source_record_sha256': source.content_sha256,
            'requirement_node_id': requirement_id,
            'relationship_edge_id': edge_id,
            'old_value': None,
            'proposed_value': note['proposed_value'],
            'rationale': note['rationale'],
            'candidate_engineering_digest': candidate['engineering_digest'],
            'candidate_snapshot_sha256': digest_obj(candidate),
            'candidate_snapshot': candidate,
            'validation_issues': issues,
            'validation_scope': 'CANONICAL_SDS_SCHEMA_CANDIDATE_ONLY',
            'semantic_qualification': 'NOT_PERFORMED',
            'actor': 'FOUNDER_LOCAL', 'authority': 'NONE',
            'independent_review': 'NOT_PERFORMED'
        }
        record_sha = digest_obj(record)
        pid, event_id, t = str(uuid4()), str(uuid4()), now()
        session.add(Proposal(id=pid, tenant_id='FOUNDER_INTERNAL', project_id=parent['project_id'],
            scope_id=source.scope_id, parent_digest=parent['engineering_digest'],
            parent_file_sha256=parent_sha, field_path='research.requirement_sds_candidate',
            status=status, payload=json.dumps(record, sort_keys=True),
            content_sha256=record_sha, created_at=t))
        audit = {'proposal_id': pid, 'source_proposal_id': proposal_id,
                 'status': status, 'parent_sha256': parent_sha,
                 'candidate_sha256': record['candidate_snapshot_sha256'],
                 'record_sha256': record_sha, 'semantic_qualification': 'NOT_PERFORMED',
                 'authority': 'NONE'}
        session.add(Event(id=event_id, proposal_id=pid, tenant_id='FOUNDER_INTERNAL',
            project_id=parent['project_id'], scope_id=source.scope_id,
            kind='RESEARCH_SDS_REQUIREMENT_CANDIDATE_PREPARED',
            payload=json.dumps(audit, sort_keys=True),
            content_sha256=digest_obj(audit), created_at=t))
        session.commit()
    return {'id': pid, 'event_id': event_id, 'status': status,
            'record_sha256': record_sha, 'record': record,
            'already_prepared': False}

@app.post('/api/v1/projects/sw1/proposals/{candidate_id}/requirement-review', status_code=201)
def prepare_requirement_advisory(candidate_id: str):
    """Persist an unreviewed, evidence-pinned checklist; never qualify/approve SDS."""
    require_migrated_schema()
    parent, parent_sha = load_parent()
    with Session(engine) as session:
        candidate, candidate_data = verified_research_record(
            session, candidate_id, 'research.requirement_sds_candidate', parent, parent_sha)
        if candidate.scope_id != 'SUBSYS:INGRESS':
            raise HTTPException(422, 'BOUNDED_INGRESS_REVIEW_ONLY')
        if (candidate_data.get('validation_scope') != 'CANONICAL_SDS_SCHEMA_CANDIDATE_ONLY'
                or candidate_data.get('semantic_qualification') != 'NOT_PERFORMED'):
            raise HTTPException(409, 'CANDIDATE_NOT_SCHEMA_ONLY')
        snapshot = candidate_data.get('candidate_snapshot')
        if not isinstance(snapshot, dict) or digest_obj(snapshot) != candidate_data.get('candidate_snapshot_sha256'):
            raise HTTPException(409, 'CANDIDATE_SNAPSHOT_TAMPERED')
        if (snapshot.get('engineering_digest') != candidate_data.get('candidate_engineering_digest')
                or engineering_digest(snapshot) != snapshot.get('engineering_digest')
                or any(i.get('severity') == 'ERROR' for i in canonical_validate(snapshot))):
            raise HTTPException(409, 'CANDIDATE_VALIDATION_INVALID')
        note_id = candidate_data.get('source_proposal_id')
        source, note = verified_research_record(
            session, note_id, 'research.requirement_note', parent, parent_sha)
        if (candidate.scope_id != source.scope_id or candidate_data.get('source_record_sha256') != source.content_sha256
                or note.get('scope_id') != source.scope_id
                or note.get('field_path') != 'research.requirement_note'
                or candidate_data.get('proposed_value') != note.get('proposed_value')):
            raise HTTPException(409, 'CANDIDATE_SOURCE_LINK_MISMATCH')

        existing = session.scalars(select(Proposal).where(
            Proposal.project_id == parent['project_id'],
            Proposal.tenant_id == 'FOUNDER_INTERNAL',
            Proposal.field_path == 'research.requirement_qualification_report')).all()
        for report in existing:
            data = json.loads(report.payload)
            if digest_obj(data) != report.content_sha256:
                raise HTTPException(409, 'STORED_RECORD_TAMPERED')
            if data.get('candidate_id') == candidate_id:
                if report.status != 'PROPOSED' or data.get('candidate_record_sha256') != candidate.content_sha256:
                    raise HTTPException(409, 'STALE_OR_INVALID_QUALIFICATION_REPORT')
                return {'id': report.id, 'record_sha256': report.content_sha256,
                        'status': report.status, 'record': data, 'already_prepared': True}

        review = build_ingress_advisory(note, parent)
        record = {
            'scope_id': source.scope_id,
            'field_path': 'research.requirement_qualification_report',
            'old_value': None,
            'proposed_value': 'Ingress requirement completeness and semantic review (advisory)',
            'rationale': 'Pinned source observations and unresolved questions; independent qualification pending.',
            'source_note_id': source.id,
            'source_note_record_sha256': source.content_sha256,
            'candidate_id': candidate.id,
            'candidate_record_sha256': candidate.content_sha256,
            'candidate_snapshot_sha256': candidate_data['candidate_snapshot_sha256'],
            'sds_parent_engineering_digest': parent['engineering_digest'],
            'sds_parent_file_sha256': parent_sha,
            'review': review,
            'reviewer_identity': 'UNREVIEWED',
            'semantic_qualification': 'NOT_SEMANTICALLY_QUALIFIED',
            'actor': 'SYSTEM_ADVISORY_CHECKLIST',
            'authority': 'NONE',
            'independent_review': 'NOT_PERFORMED',
        }
        record_sha = digest_obj(record)
        pid, event_id, t = str(uuid4()), str(uuid4()), now()
        session.add(Proposal(id=pid, tenant_id='FOUNDER_INTERNAL', project_id=parent['project_id'],
            scope_id=source.scope_id, parent_digest=parent['engineering_digest'],
            parent_file_sha256=parent_sha, field_path='research.requirement_qualification_report',
            status='PROPOSED', payload=json.dumps(record,sort_keys=True),
            content_sha256=record_sha, created_at=t))
        audit = {'proposal_id': pid, 'candidate_id': candidate.id, 'source_note_id': source.id,
                 'report_sha256': record_sha, 'semantic_qualification': 'NOT_SEMANTICALLY_QUALIFIED',
                 'authority': 'NONE', 'parent_sha256': parent_sha}
        session.add(Event(id=event_id,proposal_id=pid,tenant_id='FOUNDER_INTERNAL',
            project_id=parent['project_id'],scope_id=source.scope_id,
            kind='RESEARCH_REQUIREMENT_ADVISORY_RECORDED',
            payload=json.dumps(audit,sort_keys=True),content_sha256=digest_obj(audit),created_at=t))
        session.commit()
    return {'id':pid, 'event_id':event_id,'status':'PROPOSED','record_sha256':record_sha,
            'record':record,'already_prepared':False}

@app.post('/api/v1/projects/sw1/proposals/{report_id}/review-response', status_code=201)
def record_requirement_review_response(report_id: str, request: QualificationResponseRequest):
    """Append a human clarification as evidence, never as approval or SDS input."""
    require_migrated_schema()
    if not request.clarification_text.strip():
        raise HTTPException(422, 'EMPTY_CLARIFICATION')
    parent, parent_sha = load_parent()
    with Session(engine) as session:
        report, report_data = verified_research_record(
            session, report_id, 'research.requirement_qualification_report', parent, parent_sha)
        if (report_data.get('semantic_qualification') != 'NOT_SEMANTICALLY_QUALIFIED'
                or report_data.get('reviewer_identity') != 'UNREVIEWED'
                or report_data.get('review', {}).get('authority') != 'NONE'):
            raise HTTPException(409, 'REPORT_AUTHORITY_OR_STATUS_INVALID')
        candidate, candidate_data = verified_research_record(
            session, report_data.get('candidate_id'), 'research.requirement_sds_candidate', parent, parent_sha)
        if (candidate.content_sha256 != report_data.get('candidate_record_sha256')
                or candidate_data.get('candidate_snapshot_sha256') != report_data.get('candidate_snapshot_sha256')
                or candidate.scope_id != report.scope_id):
            raise HTTPException(409, 'REPORT_CANDIDATE_LINK_MISMATCH')
        record = {
            'scope_id': report.scope_id, 'field_path': 'research.requirement_review_response',
            'report_id': report.id, 'report_record_sha256': report.content_sha256,
            'candidate_id': candidate.id,
            'source_note_id': report_data.get('source_note_id'),
            'sds_parent_engineering_digest': parent['engineering_digest'],
            'sds_parent_file_sha256': parent_sha,
            'old_value': None, 'proposed_value': request.clarification_text.strip(),
            'rationale': 'Scoped human response recorded for subsequent review; not automatically applied.',
            'actor': 'FOUNDER_LOCAL', 'authority': 'NONE',
            'semantic_qualification': 'NOT_SEMANTICALLY_QUALIFIED',
            'independent_review': 'NOT_PERFORMED',
        }
        record_sha = digest_obj(record)
        pid, event_id, t = str(uuid4()), str(uuid4()), now()
        session.add(Proposal(id=pid,tenant_id='FOUNDER_INTERNAL',project_id=parent['project_id'],
            scope_id=report.scope_id,parent_digest=parent['engineering_digest'],
            parent_file_sha256=parent_sha,field_path='research.requirement_review_response',
            status='PROPOSED',payload=json.dumps(record,sort_keys=True),
            content_sha256=record_sha,created_at=t))
        audit = {'proposal_id': pid, 'report_id': report.id, 'candidate_id': candidate.id,
                 'record_sha256': record_sha, 'authority': 'NONE', 'parent_sha256': parent_sha}
        session.add(Event(id=event_id,proposal_id=pid,tenant_id='FOUNDER_INTERNAL',
            project_id=parent['project_id'],scope_id=report.scope_id,
            kind='RESEARCH_REQUIREMENT_CLARIFICATION_RECORDED',
            payload=json.dumps(audit,sort_keys=True),content_sha256=digest_obj(audit),created_at=t))
        session.commit()
    return {'id':pid,'event_id':event_id,'status':'PROPOSED','record_sha256':record_sha,
            'record':record}

@app.get('/api/v1/projects/sw1/proposals/{proposal_id}')
def get_proposal(proposal_id:str):
    require_migrated_schema()
    load_parent()
    with Session(engine) as session:
        p=session.get(Proposal,proposal_id)
        if not p:raise HTTPException(404,'UNKNOWN_PROPOSAL')
        record=json.loads(p.payload)
        if digest_obj(record)!=p.content_sha256:raise HTTPException(409,'STORED_RECORD_TAMPERED')
        return {'id':p.id,'status':p.status,'record_sha256':p.content_sha256,'record':record,'created_at':p.created_at.isoformat()}

@app.get('/api/v1/projects/sw1/events')
def list_events(scope_id:str|None=None):
    require_migrated_schema()
    load_parent()
    with Session(engine) as session:
        query=select(Event).where(Event.project_id=='SILICANA-SW1-SINGLE-DIE').order_by(Event.created_at,Event.id)
        if scope_id:query=query.where(Event.scope_id==scope_id)
        events=list(session.scalars(query))
        for e in events:
            if digest_obj(json.loads(e.payload))!=e.content_sha256:
                raise HTTPException(409,'STORED_EVENT_TAMPERED')
        return [{'id':e.id,'proposal_id':e.proposal_id,'kind':e.kind,'scope_id':e.scope_id,
                 'created_at':e.created_at.isoformat(),'payload':json.loads(e.payload)} for e in events]

@app.get('/api/v1/health')
def health():
    require_migrated_schema()
    parent,_=load_parent()
    return {'status':'RESEARCH_ONLY','project_id':parent['project_id'],'paid_ai_enabled':False,
            'backend':'canonical-sds-v0.5','research_dispatch_authorized':False}


@app.get('/api/v1/projects/sw1/proposals')
def list_proposals(scope_id: str | None = None):
    require_migrated_schema()
    load_parent()
    with Session(engine) as session:
        query = select(Proposal).where(
            Proposal.project_id == 'SILICANA-SW1-SINGLE-DIE',
            Proposal.tenant_id == 'FOUNDER_INTERNAL'
        ).order_by(Proposal.created_at.desc(), Proposal.id.desc())
        if scope_id:
            query = query.where(Proposal.scope_id == scope_id)
        proposals = list(session.scalars(query))
        result = []
        for p in proposals:
            record = json.loads(p.payload)
            if digest_obj(record) != p.content_sha256:
                raise HTTPException(409, 'STORED_RECORD_TAMPERED')
            result.append({'id': p.id, 'status': p.status, 'scope_id': p.scope_id,
                           'record_sha256': p.content_sha256, 'record': record,
                           'created_at': p.created_at.isoformat()})
        return result

# Same-origin browser assets; no external CDN or public auth. Run only on 127.0.0.1.
STUDIO = ROOT / 'apps' / 'studio'
@app.get('/')
def studio_home():
    return FileResponse(STUDIO / 'index.html', headers={'Cache-Control':'no-store',
                       'Content-Security-Policy': "default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"})
app.mount('/studio', StaticFiles(directory=STUDIO), name='studio-assets')

# G3 evidence bridge: pinned, read-only contractor artifacts. No authority escalation.
E1_DIR = ROOT / 'research' / 'e1_ab'
E1_FILES = ('contract/slice_contract.json','microarch/selected_proposal.json',
            'microarch/alternatives.json','microarch/compliance_matrix.json','FINAL_GATE_MATRIX.json',
            'contract/CONTRACT_DEFECTS.md','microarch/design_rationale.md')

def load_e1_evidence():
    parent, source_sha = load_parent()
    try:
        pin = json.loads((E1_DIR/'SOURCE_PIN.json').read_text())
        if pin.get('authority') != 'NO_AUTHORITY_GRANTED' or set(pin['file_sha256']) != set(E1_FILES):
            raise ValueError('EVIDENCE_MANIFEST_INVALID')
        for name in E1_FILES:
            path = E1_DIR / name
            if hashlib.sha256(path.read_bytes()).hexdigest() != pin['file_sha256'][name]:
                raise ValueError('EVIDENCE_FILE_SHA_MISMATCH:'+name)
        contract = json.loads((E1_DIR/'contract/slice_contract.json').read_text())
        proposal = json.loads((E1_DIR/'microarch/selected_proposal.json').read_text())
        options = json.loads((E1_DIR/'microarch/alternatives.json').read_text())
        matrix = json.loads((E1_DIR/'FINAL_GATE_MATRIX.json').read_text())
        payload = {k:v for k,v in contract.items() if k not in ('digest','candidate_digest','contract_digest')}
        if contract.get('digest') != digest_obj(payload):
            raise ValueError('CONTRACT_DIGEST_MISMATCH')
        parent_pin = contract.get('provenance',{}).get('parent_pin',{})
        expected = {'project_id':parent['project_id'],'revision':parent['revision'],
                    'engineering_digest':parent['engineering_digest']}
        for key,value in expected.items():
            if parent_pin.get(key) != value or proposal.get('parent_pin',{}).get(key) != value:
                raise ValueError('E1_PARENT_PIN_MISMATCH:'+key)
        if proposal.get('contract_digest') != contract['digest'] or options.get('contract_digest') != contract['digest']:
            raise ValueError('E1_CONTRACT_PIN_MISMATCH')
        if proposal.get('authority') != 'PROPOSAL_ONLY' or contract.get('frozen') is not False:
            raise ValueError('E1_UNEXPECTED_AUTHORITY')
        if matrix.get('semantic_qualification_status') != 'STRUCTURAL_ONLY_CANDIDATE':
            raise ValueError('E1_UNEXPECTED_GATE_STATE')
        return contract,proposal,options,matrix,pin,source_sha
    except (OSError,ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
        raise HTTPException(409,detail='E1_RESEARCH_EVIDENCE_INVALID:'+str(exc)) from exc

@app.get('/api/v1/projects/sw1/e1/research')
def e1_research_summary():
    require_migrated_schema()
    contract,proposal,options,matrix,pin,source_sha=load_e1_evidence()
    return {'artifact_type':'E1_AB_RESEARCH_CANDIDATE',
            'authority':'NO_AUTHORITY_GRANTED','parent_source_sha256':source_sha,
            'source_archive_sha256':pin['source_sha256'],
            'contract_digest':contract['digest'],
            'contract_authority':contract['authority'], 'contract_frozen':contract['frozen'],
            'semantic_qualification_status':matrix['semantic_qualification_status'],
            'generative_ai_demonstrated':False,'independent_review':'PENDING',
            'sds_writeback_authorized':False,'rtl_authorized':False,
            'selected_option':options.get('selected'),
            'options':options.get('options',[]),'rejected':options.get('rejected',[]),
            'gates':matrix.get('gates',{}),
            'scope_node_ids':proposal.get('scope_node_ids',[]),
            'choices':proposal.get('choices',{}),
            'known_limitations':proposal.get('limitations',[]),
            'note':'Historical contractor research candidate, not independent semantic proof or approved engineering output.'}

@app.get('/api/v1/projects/sw1/e1/traceability')
def e1_traceability():
    require_migrated_schema()
    contract,proposal,options,matrix,pin,source_sha=load_e1_evidence()
    return {'contract_digest':contract['digest'],
            'compliance_matrix':json.loads((E1_DIR/'microarch/compliance_matrix.json').read_text()),
            'research_scope':proposal.get('scope_node_ids',[]),
            'qualification':'STRUCTURAL_ONLY_CANDIDATE',
            'review':'PENDING_EXTERNAL_REVIEW'}

# G4 progressive, research-only agent orchestration. Never touches canonical SDS.
from progressive import canonical_hash, validate_stage1, validate_stage2, stage_prompt
from local_ai import local_generate

class AgentCandidateRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    candidate: dict[str,Any]
    provenance: str = Field(pattern='^(EXTERNAL_AGENT_UNVERIFIED|TEST_FIXTURE)$')
    model_id: str = Field(min_length=1,max_length=100)

class LocalGenerateRequest(BaseModel):
    model_config=ConfigDict(extra='forbid')
    stage: str = Field(pattern='^(BUFFERING|CSR_STATUS)$')

def _progressive_events(session_id: str):
    with Session(engine) as db:
        items=list(db.scalars(select(Event).where(Event.proposal_id==session_id,
                 Event.project_id=='SILICANA-SW1-SINGLE-DIE', Event.tenant_id=='FOUNDER_INTERNAL')
                 .order_by(Event.created_at,Event.id)))
    for entry in items:
        try: record=json.loads(entry.payload)
        except (ValueError,TypeError) as exc: raise HTTPException(409,'PROGRESSIVE_EVENT_JSON_INVALID') from exc
        if digest_obj(record)!=entry.content_sha256:
            raise HTTPException(409,'PROGRESSIVE_EVENT_TAMPERED')
    return [(e.kind,json.loads(e.payload)) for e in items]

def _progressive_save(session_id: str,kind: str, record:dict):
    with Session(engine) as db:
        db.add(Event(id=str(uuid4()),proposal_id=session_id,tenant_id='FOUNDER_INTERNAL',
             project_id='SILICANA-SW1-SINGLE-DIE', scope_id='SUBSYS:INGRESS' if kind!='G4_STAGE2' else 'SUBSYS:MGMT',
             kind=kind,payload=json.dumps(record,sort_keys=True),content_sha256=digest_obj(record),created_at=now()))
        db.commit()

def _progressive_context():
    require_migrated_schema()
    contract,proposal,options,matrix,pin,source_sha=load_e1_evidence()
    parent,_=load_parent()
    return contract, parent

def _progressive_state(session_id:str):
    items=_progressive_events(session_id)
    initial=[v for k,v in items if k=='G4_SESSION']
    if len(initial)!=1: raise HTTPException(404,'UNKNOWN_OR_CORRUPT_RESEARCH_SESSION')
    first=[v for k,v in items if k=='G4_STAGE1']
    second=[v for k,v in items if k=='G4_STAGE2']
    if len(first)>1 or len(second)>1 or second and not first: raise HTTPException(409,'RESEARCH_SESSION_SEQUENCE_CORRUPT')
    contract,parent=_progressive_context()
    expected={'contract_digest':contract['digest'],'parent_engineering_digest':parent['engineering_digest']}
    if any(initial[0].get(k)!=v for k,v in expected.items()):
        raise HTTPException(409,'RESEARCH_SESSION_STALE_SOURCE')
    return initial[0],first[0] if first else None,second[0] if second else None,contract

@app.post('/api/v1/projects/sw1/progressive/sessions',status_code=201)
def start_progressive_session():
    contract,parent=_progressive_context()
    sid=str(uuid4())
    record={'session_id':sid,'contract_digest':contract['digest'],
            'parent_engineering_digest':parent['engineering_digest'],
            'status':'RESEARCH_ONLY','founder_approval':False,'sds_writeback_authorized':False,
            'scope_order':['SUBSYS:INGRESS','SUBSYS:MGMT']}
    _progressive_save(sid,'G4_SESSION',record)
    return {'session_id':sid,'stage':'BUFFERING','prompt_packet':stage_prompt('BUFFERING',contract),
            'status':'AWAITING_UNREVIEWED_AGENT_OUTPUT','authority':'NONE'}

@app.get('/api/v1/projects/sw1/progressive/sessions/{session_id}')
def get_progressive_session(session_id:str):
    initial,first,second,contract=_progressive_state(session_id)
    next_stage='COMPLETE_UNREVIEWED' if second else ('CSR_STATUS' if first else 'BUFFERING')
    return {'session_id':session_id,'stage':next_stage,'research_only':True,
            'stage1':first,'stage2':second,'founder_approval':False,
            'semantic_qualification':'NOT_PERFORMED','writeback_authorized':False,
            'generative_ai_demonstrated':False,
            'note':'Local model provenance, if present, is not independent verification or measured learning.'}

@app.get('/api/v1/projects/sw1/progressive/sessions/{session_id}/next')
def get_progressive_next(session_id:str):
    _,first,second,contract=_progressive_state(session_id)
    if second: return {'stage':'COMPLETE_UNREVIEWED','authority':'NONE'}
    stage='CSR_STATUS' if first else 'BUFFERING'
    return {'stage':stage,'prompt_packet':stage_prompt(stage,contract,first['validated'] if first else None),
            'authority':'NONE','requires_independent_review':True}

@app.post('/api/v1/projects/sw1/progressive/sessions/{session_id}/stage1',status_code=201)
def post_progressive_stage1(session_id:str, request:AgentCandidateRequest):
    _,first,second,contract=_progressive_state(session_id)
    if first: raise HTTPException(409,'STAGE1_ALREADY_RECORDED')
    try: validated=validate_stage1(request.candidate,contract)
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
    record={'validated':validated,'provenance':request.provenance,'model_id':request.model_id,
            'qualified':False,'research_only':True,'model_training_occurred':False}
    _progressive_save(session_id,'G4_STAGE1',record)
    return {'stage':'BUFFERING','candidate_sha256':validated['candidate_sha256'],
            'status':'UNREVIEWED_RESEARCH_CANDIDATE','next':'CSR_STATUS','sds_mutated':False}

@app.post('/api/v1/projects/sw1/progressive/sessions/{session_id}/stage2',status_code=201)
def post_progressive_stage2(session_id:str, request:AgentCandidateRequest):
    _,first,second,contract=_progressive_state(session_id)
    if not first: raise HTTPException(409,'STAGE1_NOT_RECORDED')
    if second: raise HTTPException(409,'STAGE2_ALREADY_RECORDED')
    try: validated=validate_stage2(request.candidate,first['validated'],contract)
    except ValueError as exc:raise HTTPException(422,str(exc)) from exc
    record={'validated':validated,'provenance':request.provenance,'model_id':request.model_id,
            'qualified':False,'research_only':True,'model_training_occurred':False}
    _progressive_save(session_id,'G4_STAGE2',record)
    return {'stage':'CSR_STATUS','candidate_sha256':validated['candidate_sha256'],
            'status':'UNREVIEWED_RESEARCH_CANDIDATE','completed':'TWO_STAGE_RECORD_ONLY',
            'independent_semantic_qa':'NOT_PERFORMED','sds_mutated':False}

@app.post('/api/v1/projects/sw1/progressive/sessions/{session_id}/local-generate')
def generate_progressive_local(session_id:str,request:LocalGenerateRequest):
    _,first,second,contract=_progressive_state(session_id)
    expected='CSR_STATUS' if first else 'BUFFERING'
    if second or request.stage!=expected:raise HTTPException(409,'STAGE_NOT_READY')
    try:
        packet=stage_prompt(expected,contract,first['validated'] if first else None)
        output=local_generate(packet)
    except (RuntimeError, ValueError) as exc:raise HTTPException(403,str(exc)) from exc
    # Inference output returned, not silently committed; caller must submit candidate separately.
    return output

@app.get('/api/v1/projects/sw1/progressive/sessions')
def list_progressive_sessions():
    _progressive_context()
    with Session(engine) as db:
        items=list(db.scalars(select(Event).where(Event.kind=='G4_SESSION',
            Event.project_id=='SILICANA-SW1-SINGLE-DIE',Event.tenant_id=='FOUNDER_INTERNAL')
            .order_by(Event.created_at.desc(),Event.id.desc()).limit(50)))
    output=[]
    for e in items:
        try: data=json.loads(e.payload)
        except (ValueError,TypeError) as exc: raise HTTPException(409,'PROGRESSIVE_SESSION_JSON_INVALID') from exc
        if digest_obj(data)!=e.content_sha256: raise HTTPException(409,'PROGRESSIVE_SESSION_TAMPERED')
        output.append({'session_id':data['session_id'], 'created_at':e.created_at.isoformat(),
                       'status':'RESEARCH_ONLY', 'authority':'NONE'})
    return output
