"""S-020 Slice 4: local, bounded, source-linked customer directive transactions.

Shares Slice 3 unified_sds schema and validator. No authenticated users, approval,
AI inference, IP qualification, remote storage, DMC, RTL, or GDS.
"""
from __future__ import annotations
import copy
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

import unified_sds as u

class Rejected(Exception):
    """A directive is invalid or would change customer authority without permission."""

def _text(v, field, maxlen=240):
    if not isinstance(v,str) or not v.strip() or len(v)>maxlen:
        raise Rejected(f'{field}: nonempty text required (max {maxlen} chars)')
    return v.strip()

def _optional(v, field, maxlen=240):
    return None if v is None or v=='' else _text(v,field,maxlen)

def _keys(cmd,required,optional=()):
    unknown=set(cmd)-set(required)-set(optional)
    if unknown:raise Rejected('Unknown command fields: '+', '.join(sorted(unknown)))
    missing=set(required)-set(cmd)
    if missing:raise Rejected('Missing command fields: '+', '.join(sorted(missing)))

def _node(nid,kind,name,refs,data,origin='CUSTOMER_SOURCE',status='CANDIDATE'):
    return {'id':nid,'kind':kind,'name':name,'status':status,'origin':origin,
            'source_refs':refs,'source_line':None,'data':data}

def _edge(eid,kind,src,dst,refs,data=None):
    return {'id':eid,'kind':kind,'src':src,'dst':dst,'source_refs':refs,
            'source_line':None,'data':data or {}}

def _check(s):
    errors=[i for i in u.validate(s) if i['severity']=='ERROR']
    if errors:raise Rejected('SDS validation failed: '+str(errors[:3]))

def _record(s,action,data):
    num=len(s['intake']['records'])+1
    rid=f'STUDIO-EVENT-{num:05d}'
    rec={'record_id':rid,'kind':'CUSTOMER_DIRECTIVE','record_version':1,
         'project_id':s['project_id'],'lifecycle':'CANDIDATE','origin':'CUSTOMER_SOURCE',
         'authority':'UNAUTHENTICATED_LOCAL_INPUT','source_refs':[rid],
         'relations':[],'data':{'action':action,'entered':copy.deepcopy(data)}}
    s['intake']['records'].append(rec)
    s['intake']['record_set_revision']+=1
    s['intake']['records_sha256']=u.sha(s['intake']['records'])
    return rid

def _append_edge(s,kind,a,b,refs,data=None):
    return s['edges'].append(_edge(f'EDGE-{len(s["edges"])+1:05d}',kind,a,b,refs,data))

def create(project_id,product_name):
    project_id=_text(project_id,'project_id',120)
    product_name=_text(product_name,'product_name')
    # These are local unverified input records, NOT signed customer claims.
    s={'schema_version':'silicana-sds-v0.4-unified-candidate',
       'project_id':project_id,'revision':0,'maturity':'SOURCE_INTAKE',
       'intake':{'legacy_schema':'studio-customer-capture-v0.1-CANDIDATE',
                 'original_file_sha256':u.sha({'project_id':project_id,'product_name':product_name}),
                 'record_set_revision':0,'records_sha256':u.sha([]),'records':[],'approved':False},
       'source_catalog':[],
       'fixture_identity':{'provenance':'LOCAL_USER_INPUT_NOT_AUTHENTICATED',
                           'facts_sha256':None,'source_snapshot_pinned':False},
       'nodes':[],'edges':[],
       'coverage':{'scope':'BOUNDED_RESEARCH','topology_complete':False,
                   'pins_complete':False,'address_map_complete':False,'csr_complete':False,
                   'clock_reset_complete':False,'ip_qualification_complete':False},
       'authorizations':{'customer_approved':False,'engineering_implementation':False,
                         'dmc_dispatch':False,'release_approved':False}}
    rid=_record(s,'CREATE_PRODUCT',{'name':product_name})
    s['nodes'].append(_node('PRODUCT:ROOT','PRODUCT',product_name,[rid],
                  {'definition_state':'CUSTOMER_ENTERED_UNVERIFIED'}))
    _check(s)
    return s

def transaction(s,cmd,expected_revision,expected_sha):
    if not isinstance(cmd,dict):raise Rejected('Command must be a JSON object')
    if type(expected_revision)!=int or expected_revision!=s['revision'] or expected_sha!=u.sha(s):
        raise Rejected('Stale revision/hash: refresh before editing')
    _keys(cmd,('action',),('name','mandate','vendor','version','plane','src','dst','protocol','statement','ip_id','new_ip_name'))
    action=cmd['action']
    t=copy.deepcopy(s)
    ids={n['id']:n for n in t['nodes']}
    if action=='DECLARE_PLANE':
        _keys(cmd,('action','plane'))
        plane=_text(cmd['plane'],'plane').upper()
        if plane not in ('CONTROL','DATAPATH'):raise Rejected('Only CONTROL and DATAPATH planes supported in Slice 4')
        nid='PLANE:'+plane
        if nid in ids:raise Rejected('Plane already defined')
        rid=_record(t,action,{'plane':plane})
        t['nodes'].append(_node(nid,'SUBSYSTEM',plane.title()+' plane',[rid],
                       {'architectural_role':plane,'details':'UNKNOWN'}))
        _append_edge(t,'CONTAINS','PRODUCT:ROOT',nid,[rid])
    elif action=='NOMINATE_IP':
        _keys(cmd,('action','name','mandate'),('vendor','version','plane'))
        name=_text(cmd['name'],'name')
        mandate=_text(cmd['mandate'],'mandate').upper()
        if mandate not in ('MANDATED','PREFERRED','OPEN','UNRESOLVED'):
            raise Rejected('Invalid mandate')
        if any(n['kind']=='IP_INSTANCE' and n['name'].casefold()==name.casefold() for n in t['nodes']):
            raise Rejected('IP instance name already nominated')
        plane=cmd.get('plane')
        if plane not in (None,'','CONTROL','DATAPATH'):
            raise Rejected('Unknown plane selection')
        if plane and ('PLANE:'+plane) not in ids:
            raise Rejected('Declare the plane before assigning an IP')
        vendor=_optional(cmd.get('vendor'),'vendor')
        version=_optional(cmd.get('version'),'version')
        entered={'name':name,'mandate':mandate,'vendor':vendor,'version':version,
                 'plane':plane or None}
        rid=_record(t,action,entered)
        new_id=f'IP:{sum(n["kind"]=="IP_INSTANCE" for n in t["nodes"])+1:04d}'
        t['nodes'].append(_node(new_id,'IP_INSTANCE',name,[rid],{
            'mandate':mandate,'vendor':vendor,'version':version,
            'plane_ref':'PLANE:'+plane if plane else None,
            'interfaces':'UNKNOWN','ip_rights':'UNKNOWN','technology':'UNKNOWN',
            'physical_views':'UNKNOWN','qualification':'NOT_VERIFIED'}))
        if plane:_append_edge(t,'CONTAINS','PLANE:'+plane,new_id,[rid])
        else:_append_edge(t,'CONTAINS','PRODUCT:ROOT',new_id,[rid])
    elif action=='INTENDED_FLOW':
        _keys(cmd,('action','src','dst'),('protocol',))
        src=_text(cmd['src'],'src');dst=_text(cmd['dst'],'dst')
        if src==dst:raise Rejected('Self flow unsupported in first slice')
        if src not in ids or dst not in ids or any(ids[i]['kind']!='IP_INSTANCE' for i in (src,dst)):
            raise Rejected('Flow endpoints must be nominated IP instance IDs')
        if any(e['kind']=='INTENDED_FLOW' and e['src']==src and e['dst']==dst for e in t['edges']):
            raise Rejected('Already recorded this intended flow')
        protocol=_optional(cmd.get('protocol'),'protocol')
        rid=_record(t,action,{'src':src,'dst':dst,'protocol':protocol})
        _append_edge(t,'INTENDED_FLOW',src,dst,[rid],{
            'intent_state':'CUSTOMER_DIRECTED_UNVERIFIED','protocol':protocol,
            'port_mapping':'UNKNOWN','compatibility':'NOT_EVALUATED'})
    elif action=='ADD_REQUIREMENT':
        _keys(cmd,('action','statement'))
        statement=_text(cmd['statement'],'statement',1500)
        rid=_record(t,action,{'statement':statement})
        nid=f'REQ:{sum(n["kind"]=="REQUIREMENT" for n in t["nodes"])+1:04d}'
        t['nodes'].append(_node(nid,'REQUIREMENT',statement[:80],[rid],{
            'original_statement':statement,'measure_definition':'NOT_PARSED',
            'customer_approved':False}))
        _append_edge(t,'CONSTRAINS',nid,'PRODUCT:ROOT',[rid],{'status':'DIRECTED_UNVERIFIED'})
    elif action=='PROPOSE_IP_REPLACEMENT':
        _keys(cmd,('action','ip_id','new_ip_name'))
        old=ids.get(cmd['ip_id'])
        if not old or old['kind']!='IP_INSTANCE':raise Rejected('IP instance does not exist')
        if old['data']['mandate']=='MANDATED':
            raise Rejected('MANDATED IP cannot be replaced or proposed for automatic substitution')
        name=_text(cmd['new_ip_name'],'new_ip_name')
        rid=_record(t,action,{'ip_id':cmd['ip_id'],'new_ip_name':name})
        nid=f'DECISION:{sum(n["kind"]=="DECISION" for n in t["nodes"])+1:04d}'
        t['nodes'].append(_node(nid,'DECISION',f'Explore replacement for {old["name"]}',[rid],{
           'existing_ip_ref':cmd['ip_id'],'suggested_name':name,'approval':'NONE'},
           origin='ENGINEERING_PROPOSAL',status='UNRESOLVED'))
        _append_edge(t,'RELATED_TO',nid,old['id'],[rid])
    else:raise Rejected('Unknown or unauthorized action: '+str(action))
    t['revision']+=1
    if t['maturity']=='SOURCE_INTAKE':t['maturity']='EXPLORATION'
    _check(t)
    return t

def questions(s):
    """Deterministic known-gap prompts. Not AI reasoning, not qualification."""
    q=[]
    planes={n['data']['architectural_role'] for n in s['nodes'] if n['kind']=='SUBSYSTEM'}
    for p in ('CONTROL','DATAPATH'):
        if p not in planes:q.append(f'Define {p.lower()} plane')
    ips=[n for n in s['nodes'] if n['kind']=='IP_INSTANCE']
    if not ips:q.append('Nominate at least one expected customer IP')
    for n in ips:
        for f,label in [('vendor','vendor'),('version','version'),('plane_ref','plane assignment')]:
            if not n['data'][f]:q.append(f'{n["name"]}: missing {label}')
        q.append(f'{n["name"]}: interfaces, rights, technology and physical views unverified')
    if not any(e['kind']=='INTENDED_FLOW' for e in s['edges']):
        q.append('No customer-directed IP-to-IP flows declared')
    if not any(n['kind']=='REQUIREMENT' for n in s['nodes']):
        q.append('No product requirements entered')
    return q

def display(s):
    issues=u.validate(s)
    return {'sds':s,'sha256':u.sha(s),'summary':u.summary(s,issues),
            'issues':issues,'questions':questions(s),
            'mode':'LOCAL_RESEARCH_CANDIDATE_NOT_CUSTOMER_APPROVED'}

class LocalStore:
    """One atomically replaced envelope: canonical SDS + linear hash-checkable audit."""
    def __init__(self,path):self.path=Path(path)
    def initialize(self,project_id,product_name):
        if self.path.exists():raise Rejected('Project state already exists; no overwrite')
        s=create(project_id,product_name)
        h={'sequence':0,'action':'CREATE_PROJECT','previous_sha256':None,
           'previous_revision':None,'result_sha256':u.sha(s),'result_revision':0}
        self._write({'sds':s,'history':[h]})
        return s
    def _write(self,payload):
        self.path.parent.mkdir(parents=True,exist_ok=True)
        tmp=None
        try:
            with NamedTemporaryFile('w',dir=self.path.parent,delete=False,encoding='utf-8') as f:
                tmp=f.name
                json.dump(payload,f,indent=2,ensure_ascii=False,sort_keys=True)
                f.write('\n');f.flush();os.fsync(f.fileno())
            os.replace(tmp,self.path)
        finally:
            if tmp and os.path.exists(tmp):os.unlink(tmp)
    def load(self):
        if not self.path.exists():raise Rejected('Project not initialized')
        payload=json.loads(self.path.read_text(encoding='utf-8'))
        s=payload['sds'];history=payload['history']
        _check(s)
        if not history or history[0]['sequence']!=0 or history[0]['previous_sha256'] is not None or history[0]['result_revision']!=0:
            raise Rejected('Invalid genesis audit record')
        for i,h in enumerate(history):
            if h['sequence']!=i or h['result_revision']!=i:
                raise Rejected('Broken revision sequence')
            if i and (h['previous_sha256']!=history[i-1]['result_sha256'] or h['previous_revision']!=i-1):
                raise Rejected('Broken audit link')
        if history[-1]['result_sha256']!=u.sha(s) or history[-1]['result_revision']!=s['revision']:
            raise Rejected('SDS state and audit log do not match')
        return payload
    def commit(self,cmd,expected_revision,expected_sha):
        p=self.load();s=p['sds']
        t=transaction(s,cmd,expected_revision,expected_sha)
        p['history'].append({'sequence':t['revision'],'action':cmd['action'],
           'previous_sha256':u.sha(s),'previous_revision':s['revision'],
           'result_sha256':u.sha(t),'result_revision':t['revision'],
           'input_sha256':u.sha(cmd)})
        p['sds']=t;self._write(p)
        return t
