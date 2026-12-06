#!/usr/bin/env python3
"""G5 gated two-step local-model experiment; never silently substitutes fixtures.

--probe checks local inference availability without creating a research session.
--run performs actual requests to the local Ollama adapter using existing G4 API.
All output remains unreviewed and no SDS write-back occurs.
"""
from __future__ import annotations
import argparse, datetime, hashlib, json, os, sys, urllib.request
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'services'/'api'),str(ROOT/'scripts'),str(ROOT/'sds-core'/'src')]
from fastapi.testclient import TestClient
from app import app
from db_migrate import migrate


def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(',', ':'),ensure_ascii=False).encode()).hexdigest()


def probe():
    status={'mode':'LOCAL_ONLY','paid_ai_allowed':False,'real_inference_completed':False,
            'enabled':os.getenv('SILICANA_LOCAL_AI_ENABLED')=='1',
            'model':os.getenv('SILICANA_OLLAMA_MODEL',''),
            'adapter':'http://127.0.0.1:11434/api/generate', 'available':False,
            'authority':'NO_AUTHORITY_GRANTED'}
    try:
        with urllib.request.urlopen('http://127.0.0.1:11434/api/tags',timeout=2) as r:
            models=json.load(r).get('models',[])
        status['available']=any(x.get('name')==status['model'] for x in models)
        status['model_count']=len(models)
        if not status['available']:status['blocker']='CONFIGURED_MODEL_NOT_INSTALLED'
    except Exception as exc:
        status['blocker']='LOCAL_MODEL_RUNTIME_UNREACHABLE'
        status['error_type']=type(exc).__name__
    if not status['enabled']:status['blocker']='LOCAL_AI_DISABLED'
    elif not status['model']:status['blocker']='LOCAL_MODEL_NOT_CONFIGURED'
    return status


def parse_candidate(raw):
    if not isinstance(raw,str) or not raw or len(raw)>30000:
        raise ValueError('MODEL_TEXT_EMPTY_OR_OVERSIZED')
    result=json.loads(raw)
    if not isinstance(result,dict):raise ValueError('MODEL_JSON_MUST_BE_OBJECT')
    return result


def request_success(client,method,path,**kwargs):
    response=getattr(client,method)(path,**kwargs)
    if response.status_code>=300:
        raise ValueError(f'API_{response.status_code}:{response.text[:500]}')
    return response.json()


def run_trial(output_dir:Path):
    p=probe()
    if not (p['enabled'] and p['available'] and p['model']):
        return {'outcome':'BLOCKED_NO_LOCAL_MODEL','probe':p,'claims':{'generative_ai_demonstrated':False,'qualified':False}}
    output_dir.mkdir(parents=True, exist_ok=True)
    (ROOT/'db').mkdir(parents=True,exist_ok=True)
    migrate()
    client=TestClient(app)
    base='/api/v1/projects/sw1/progressive/sessions'
    source=request_success(client,'get','/api/v1/projects/sw1/sds')
    before=(source['engineering_digest'],source['file_sha256'])
    started=request_success(client,'post',base)
    sid=started['session_id']; root=f'{base}/{sid}'
    trial={'outcome':'IN_PROGRESS','session_id':sid,'model':p['model'],'provider':'ollama_local',
           'parent_engineering_digest':before[0],'parent_file_sha256':before[1],
           'paid_api_calls':0,'authority':'NO_AUTHORITY_GRANTED',
           'generative_ai_demonstrated':False,'qualified':False,'stages':[]}
    try:
        for stage,endpoint in [('BUFFERING','stage1'),('CSR_STATUS','stage2')]:
            packet=request_success(client,'get',root+'/next')
            if packet['stage']!=stage:raise ValueError('WRONG_STAGE_SEQUENCE')
            generated=request_success(client,'post',root+'/local-generate',json={'stage':stage})
            if generated.get('provenance')!='ACTUAL_LOCAL_MODEL_OUTPUT_UNREVIEWED' or generated.get('provider')!='ollama_local':
                raise ValueError('MODEL_PROVENANCE_INVALID')
            candidate=parse_candidate(generated.get('generated_text'))
            # Preserve actual model input/output BEFORE candidate validation.
            # This is unreviewed proprietary engineering evidence; local storage only.
            raw_evidence={'stage':stage,'model':p['model'],'provider':'ollama_local',
                          'prompt_packet':packet['prompt_packet'],
                          'raw_model_text':generated['generated_text'],
                          'source_parent_digest':before[0],
                          'source_parent_file_sha256':before[1],
                          'authority':'NO_AUTHORITY_GRANTED'}
            raw_path=output_dir/('g5_'+sid+'_'+stage.lower()+'_raw.json')
            raw_path.write_text(json.dumps(raw_evidence,sort_keys=True,indent=2)+'\n')
            record={'stage':stage,'raw_evidence_file':raw_path.name,'prompt_digest':digest(packet['prompt_packet']),
                    'model_output_sha256':hashlib.sha256(generated['generated_text'].encode()).hexdigest(),
                    'candidate':candidate,'validation':'PENDING',
                    'origin':'ACTUAL_LOCAL_MODEL_OUTPUT_UNREVIEWED'}
            trial['stages'].append(record)
            # This API uses the conservative EXTERNAL_AGENT_UNVERIFIED label for all
            # externally submitted candidates, including local model output.
            result=request_success(client,'post',root+'/'+endpoint,json={'candidate':candidate,
                        'provenance':'EXTERNAL_AGENT_UNVERIFIED','model_id':p['model']})
            record['validation']='STRUCTURAL_ACCEPTED_UNREVIEWED'
            record['candidate_sha256']=result['candidate_sha256']
        after=request_success(client,'get','/api/v1/projects/sw1/sds')
        if (after['engineering_digest'],after['file_sha256'])!=before:
            raise ValueError('PARENT_CHANGED_DURING_TRIAL')
        state=request_success(client,'get',root)
        if state['stage']!='COMPLETE_UNREVIEWED' or state['writeback_authorized']:
            raise ValueError('INTEGRITY_OR_AUTHORITY_STATE_INVALID')
        trial['outcome']='TWO_REAL_MODEL_OUTPUTS_STRUCTURALLY_ACCEPTED_PENDING_INDEPENDENT_QA'
        trial['generative_ai_demonstrated']=True # Actual local generation only; NOT quality or autonomy proof
    except Exception as exc:
        trial['outcome']='FAIL_OR_INCONCLUSIVE'
        trial['failure']=str(exc)
    finally:
        output_dir.mkdir(parents=True,exist_ok=True)
        path=output_dir/('g5_'+sid+'.json')
        path.write_text(json.dumps(trial,sort_keys=True,indent=2)+'\n')
        trial['report_path']=str(path)
    return trial


def main():
    ap=argparse.ArgumentParser()
    mode=ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--probe',action='store_true')
    mode.add_argument('--run',action='store_true')
    ap.add_argument('--output-dir',type=Path,default=ROOT/'evidence'/'g5_trials')
    args=ap.parse_args()
    result=probe() if args.probe else run_trial(args.output_dir)
    print(json.dumps(result,indent=2,sort_keys=True))
    return 0 if args.probe or result['outcome'].startswith('TWO_REAL_') else 2

if __name__=='__main__':sys.exit(main())
