#!/usr/bin/env python3
"""Import on-demand assistant-authored proposals; NOT autonomous local inference.

Requires exact project source, validates through existing G4 endpoints, saves provenance.
Never upgrades authority or claims independent design verification.
"""
from __future__ import annotations
import json,hashlib,sys,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'services/api'),str(ROOT/'scripts'),str(ROOT/'sds-core/src')]
from db_migrate import migrate
from fastapi.testclient import TestClient
from app import app
from progressive import canonical_hash

def run():
    migrate();c=TestClient(app)
    source=c.get('/api/v1/projects/sw1/sds');assert source.status_code==200,source.text
    before=source.json();assert not any(before['authorizations'].values())
    root=ROOT/'research/g5_assistant_trial'
    s1=json.loads((root/'stage1_ai_authored.json').read_text())
    s2=json.loads((root/'stage2_ai_authored_template.json').read_text())
    start=c.post('/api/v1/projects/sw1/progressive/sessions');assert start.status_code==201,start.text
    sid=start.json()['session_id'];endpoint=f'/api/v1/projects/sw1/progressive/sessions/{sid}'
    packet1=c.get(endpoint+'/next').json();assert packet1['stage']=='BUFFERING'
    first=c.post(endpoint+'/stage1',json={'candidate':s1,'provenance':'EXTERNAL_AGENT_UNVERIFIED','model_id':'GPT-6-chat-no-inference-api-trace'})
    assert first.status_code==201,first.text
    digest1=first.json()['candidate_sha256'];assert digest1==canonical_hash(s1)
    packet2=c.get(endpoint+'/next').json();assert packet2['stage']=='CSR_STATUS'
    assert packet2['prompt_packet']['upstream_stage1']['candidate_sha256']==digest1
    s2['upstream_candidate_sha256']=digest1
    second=c.post(endpoint+'/stage2',json={'candidate':s2,'provenance':'EXTERNAL_AGENT_UNVERIFIED','model_id':'GPT-6-chat-no-inference-api-trace'})
    assert second.status_code==201,second.text
    state=c.get(endpoint);assert state.status_code==200,state.text
    state=state.json();assert state['stage']=='COMPLETE_UNREVIEWED'
    after=c.get('/api/v1/projects/sw1/sds').json()
    assert (after['engineering_digest'],after['file_sha256'])==(before['engineering_digest'],before['file_sha256'])
    assert not state['writeback_authorized'] and not state['generative_ai_demonstrated']
    result={'result':'TWO_CONNECTED_ASSISTANT_AUTHORED_CANDIDATES_STRUCTURALLY_ACCEPTED',
      'mode':'SUPERVISED_CHAT_AI_AUTHORING_IMPORT_NOT_LOCAL_AUTONOMOUS_INFERENCE',
      'provider_traces':'NONE','model_claim':'GPT-6 conversation assistant authored candidate documents; not authenticated model API output',
      'session_id':sid,'source_contract_digest':packet1['prompt_packet']['contract_digest'],
      'parent_engineering_digest':before['engineering_digest'],'parent_file_sha256':before['file_sha256'],
      'stage1_sha256':digest1,'stage2_sha256':second.json()['candidate_sha256'],
      'upstream_dependency_verified':True,'sds_unchanged':True,
      'local_model_executed':False,'cloud_api_calls':0,'model_learning_demonstrated':False,
      'independent_semantic_qa':'NOT_PERFORMED','founder_approval':False,'writeback_authorized':False}
    out=root/'execution_result.json';out.write_text(json.dumps(result,indent=2)+'\n')
    (root/'stage2_integrated.json').write_text(json.dumps(s2,indent=2)+'\n')
    print(json.dumps(result,indent=2))
if __name__=='__main__':run()
