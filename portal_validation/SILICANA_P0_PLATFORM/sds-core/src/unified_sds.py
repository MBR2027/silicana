"""SILICANA S-020 Slice 3: unified, typed candidate SDS for two unrelated products.

The OpenTitan import is from a manually curated excerpt (NOT a full source import).
No customer approval, implementation permission, semantic closure or tapeout proof.
A single canonical record format now contains intake + source catalog + architectural graph.
"""
from __future__ import annotations
import hashlib, json, re
from collections import defaultdict
from pathlib import Path
from jsonschema import Draft202012Validator

ROOT=Path(__file__).resolve().parent.parent
SCHEMA=json.loads((ROOT/'src/unified_sds.schema.json').read_text())

def sha(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()).hexdigest()

def make_supplier_sds(facts):
    """Explicitly selects facts from the existing curated OpenTitan excerpt."""
    nodes=[]; edges=[]
    def insert(nid,kind,name,src=None,line=None,**data):
        nodes.append({'id':nid,'kind':kind,'name':name,'status':'CANDIDATE',
                      'origin':'SUPPLIER_SOURCE','source_refs':[src] if src else [],
                      'source_line':line,'data':data})
    def link(kind,a,b,source=None,line=None,**data):
        edges.append({'id':f'EDGE-{len(edges)+1:04}','kind':kind,'src':a,'dst':b,
                      'source_refs':[source] if source else [],'source_line':line,'data':data})
    p=facts['product']; insert('SOC:EARLGREY','PRODUCT',p['name'],p['source'],p['line'])
    f=facts['fabric'];insert('FAB:MAIN','FABRIC',f['name'],f['source'],f['line'])
    link('CONTAINS','SOC:EARLGREY','FAB:MAIN',f['source'],f['line'])
    for pd in facts['power_domains']:
        ident='PD:'+pd['name'];insert(ident,'POWER_DOMAIN',pd['name'],pd['source'],pd['line'])
        link('CONTAINS','SOC:EARLGREY',ident,pd['source'],pd['line'])
    for cl in facts['clock_sources']:
        ident='SRC_CLK:'+cl['name'];insert(ident,'CLOCK_SOURCE',cl['name'],cl['source'],cl['line'],frequency_hz=cl['freq_hz'])
        link('CONTAINS','SOC:EARLGREY',ident,cl['source'],cl['line'])
    for ep in f['endpoints']:
        ident='EP:'+ep['name']
        insert(ident,'FABRIC_ENDPOINT',ep['name'],ep['source'],ep['line'],
               role=ep['role'],fabric_ref='FAB:MAIN',clock_port=ep['clock'],reset_port=ep['reset'],
               domain_binding='UNRESOLVED')
        link('FABRIC_ENDPOINT_OF','FAB:MAIN',ident,ep['source'],ep['line'])
    for rt in f['selected_routes']:
        link('ROUTE_TO','EP:'+rt['host'],'EP:'+rt['device'],rt['source'],rt['line'],source_declared=True)
    # Distinguish address-space authority: a base address does not imply a window extent.
    insert('SPACE:hart','ADDRESS_SPACE','hart',p['source'],p['line'],address_bits=None)
    link('CONTAINS','SOC:EARLGREY','SPACE:hart',p['source'],p['line'])
    for a in facts['address_anchors']:
        ident='BASE:'+a['name']
        insert(ident,'ADDRESS_ANCHOR',a['name'],a['source'],a['line'],space_ref='SPACE:'+a['address_space'],
               base=int(a['base'],16),size_bytes=None,clock_name=a['clock'],reset_name=a['reset'],
               size_state='UNKNOWN_FROM_EXCERPT')
        link('CONTAINS','SOC:EARLGREY',ident,a['source'],a['line'])
    return {'schema_version':'silicana-sds-v0.4-unified-candidate','project_id':'opentitan-earlgrey-excerpt',
        'revision':0,'maturity':'SOURCE_INTAKE','intake':None,
        'source_catalog':[{'id':s['id'],'locator':s['url'],'revision':None,'source_sha256':s['source_sha256'],
                           'verification':'CURATED_EXCERPT_ONLY'} for s in facts['sources']],
        'fixture_identity':{'provenance':'CURATED_PUBLIC_SOURCE_EXCERPT','facts_sha256':sha(facts),
                            'source_snapshot_pinned':False},
        'nodes':nodes,'edges':edges,
        'coverage':{'scope':'PARTIAL_EXCERPT','topology_complete':False,'pins_complete':False,
                    'address_map_complete':False,'csr_complete':False,'clock_reset_complete':False,
                    'ip_qualification_complete':False},
        'authorizations':{'customer_approved':False,'engineering_implementation':False,
                          'dmc_dispatch':False,'release_approved':False}}

def make_intake_sds(legacy, original_file_sha256):
    """Preserve all existing legacy v0.3 candidate records in one SDS object, not a second graph."""
    if len(legacy['records'])!=len({x['record_id'] for x in legacy['records']}):
        raise ValueError('Duplicate legacy record IDs')
    return {'schema_version':'silicana-sds-v0.4-unified-candidate',
        'project_id':legacy['project_id'],'revision':0,'maturity':'SOURCE_INTAKE',
        'intake':{'legacy_schema':legacy['schema_version'],'original_file_sha256':original_file_sha256,
                  'record_set_revision':legacy['record_set_revision'],'records_sha256':sha(legacy['records']),
                  'records':legacy['records'],'approved':False},
        'source_catalog':[],'fixture_identity':{'provenance':'PRIOR_A008_S013_CANDIDATE',
                                  'facts_sha256':None,'source_snapshot_pinned':False},
        'nodes':[],'edges':[],
        'coverage':{'scope':'INTAKE_ONLY','topology_complete':False,'pins_complete':False,
                    'address_map_complete':False,'csr_complete':False,'clock_reset_complete':False,
                    'ip_qualification_complete':False},
        'authorizations':{'customer_approved':False,'engineering_implementation':False,
                          'dmc_dispatch':False,'release_approved':False}}

def validate(sds):
    issues=[]
    def flag(sev,code,where,detail):issues.append({'severity':sev,'code':code,'where':where,'detail':detail})
    errors=list(Draft202012Validator(SCHEMA).iter_errors(sds))
    for e in errors:flag('ERROR','SCHEMA','/'.join(map(str,e.absolute_path)),e.message)
    if errors:return issues
    by={n['id']:n for n in sds['nodes']}
    ids=[n['id'] for n in sds['nodes']]
    if len(ids)!=len(set(ids)):flag('ERROR','DUPLICATE_NODE_ID','nodes','Duplicate node IDs')
    ei=[e['id'] for e in sds['edges']]
    if len(ei)!=len(set(ei)):flag('ERROR','DUPLICATE_EDGE_ID','edges','Duplicate edge IDs')
    schema_ver = sds.get('schema_version', '')
    is_v05 = schema_ver == 'silicana-sds-v0.5'
    # v0.4 path: any true authorization flag is illegal (unchanged research rule)
    if not is_v05 and any(sds.get('authorizations', {}).values()):
        flag('ERROR', 'UNAUTHORIZED_PROMOTION', 'authorizations',
             'Research candidate has no customer signature or dispatch authority')
    # v0.5 path: maturity labels above INTEGRATION_CANDIDATE require validated scoped authority
    if is_v05:
        maturity = sds.get('maturity')
        gated = {
            'PRODUCT_INTENT_BASELINE': 'PRODUCT_INTENT',
            'IMPLEMENTATION_READY': 'IMPLEMENTATION',
            'RELEASE_CANDIDATE': 'PHYSICAL_RELEASE',
        }
        if maturity in gated:
            try:
                from authority import is_scope_authorized
                boundary = list(sds.get('scope_boundary') or [
                    n['id'] for n in sds.get('nodes', []) if n.get('kind') != 'EVIDENCE'
                ])
                if not boundary:
                    flag('ERROR', 'MATURITY_WITHOUT_SCOPE', 'maturity',
                         f'{maturity} requires a nonempty engineering scope_boundary')
                else:
                    ok, reason = is_scope_authorized(sds, gated[maturity], boundary)
                    if not ok:
                        flag('ERROR', 'MATURITY_WITHOUT_AUTHORITY', 'maturity',
                             f'{maturity} requires validated {gated[maturity]} authorization: {reason}')
            except Exception as ex:
                flag('ERROR', 'MATURITY_AUTHORITY_CHECK_FAILED', 'maturity', str(ex))
        # Derived authorizations flags must not claim True without matching scope auth
        auth = sds.get('authorizations') or {}
        flag_to_gate = {
            'customer_approved': 'PRODUCT_INTENT',
            'engineering_implementation': 'IMPLEMENTATION',
            'dmc_dispatch': 'INTEGRATION',
            'release_approved': 'PHYSICAL_RELEASE',
        }
        if any(auth.values()):
            try:
                from authority import is_scope_authorized
                boundary = list(sds.get('scope_boundary') or [
                    n['id'] for n in sds.get('nodes', []) if n.get('kind') != 'EVIDENCE'
                ])
                for flag_name, gate in flag_to_gate.items():
                    if auth.get(flag_name):
                        ok, reason = is_scope_authorized(sds, gate, boundary)
                        if not ok:
                            flag('ERROR', 'DERIVED_AUTH_INVALID', flag_name,
                                 f'{flag_name}=true without validated {gate}: {reason}')
            except Exception as ex:
                flag('ERROR', 'DERIVED_AUTH_CHECK_FAILED', 'authorizations', str(ex))
    if sds.get('stage_contracts'):
        from stage_contracts import check_stage_contracts
        for problem in check_stage_contracts(sds):
            flag('ERROR', 'STAGE_CONTRACT_INVALID', 'stage_contracts', problem)
    catalog={s['id']:s for s in sds['source_catalog']}
    if len(catalog)!=len(sds['source_catalog']):flag('ERROR','DUPLICATE_SOURCE','source_catalog','Duplicate source IDs')
    recset=sds['intake']
    records={r['record_id']:r for r in recset['records']} if recset else {}
    if recset:
        if len(records)!=len(recset['records']):flag('ERROR','DUPLICATE_INTAKE','intake','Duplicate intake records')
        if sha(recset['records'])!=recset['records_sha256']:
            flag('ERROR','INTAKE_MUTATED','intake','Stored intake records changed without a new source identity')
        if recset['approved']:flag('ERROR','INTAKE_APPROVAL_UNAUTHORIZED','intake','No authenticated customer approval')
    for o in (*sds['nodes'],*sds['edges']):
        for src in o.get('source_refs',[]):
            if src not in catalog and src not in records:
                flag('ERROR','UNKNOWN_SOURCE_REF',o['id'],f'Unknown source/record identity: {src}')
        if o.get('source_line') is not None and (not o.get('source_refs') or not all(src in catalog for src in o.get('source_refs',[]))):
            flag('ERROR','SOURCE_LOCATION_MISMATCH',o['id'],'Line number must refer to a real source catalog entry')
    for e in sds['edges']:
        if e['src'] not in by or e['dst'] not in by:flag('ERROR','DANGLING_EDGE',e['id'],'Unresolved graph endpoint')
    # S-020 Slice 4: an intended customer flow is a stated design directive, NOT a wired route.
    for e in sds['edges']:
        if e['kind']!='INTENDED_FLOW':continue
        if e['src']==e['dst']:
            flag('ERROR','SELF_DIRECTED_FLOW',e['id'],'Self-flow requires explicit specialized modeling')
        d=e['data']
        if d.get('intent_state')!='CUSTOMER_DIRECTED_UNVERIFIED' or not e.get('source_refs'):
            flag('ERROR','UNSUPPORTED_FLOW_CLAIM',e['id'],'Flow must remain source-linked and unverified')
        for endpoint in (e['src'],e['dst']):
            if endpoint in by and by[endpoint]['kind']!='IP_INSTANCE':
                flag('ERROR','FLOW_NOT_IP_INSTANCE',e['id'],'Slice 4 only supports IP-to-IP intended flows')
        flag('BLOCKER','FLOW_NOT_ELABORATED',e['id'],'Customer flow not a validated port/protocol-level connection')
    # Hierarchy and architecture edge-type validation
    parents=defaultdict(set);children=defaultdict(list)
    for e in sds['edges']:
        a=by.get(e['src']);b=by.get(e['dst'])
        if not a or not b:continue
        if e['kind']=='CONTAINS':
            parents[e['dst']].add(e['src']);children[e['src']].append(e['dst'])
        if e['kind']=='FABRIC_ENDPOINT_OF' and (a['kind']!='FABRIC' or b['kind']!='FABRIC_ENDPOINT' or b['data'].get('fabric_ref')!=a['id']):
            flag('ERROR','FABRIC_ENDPOINT_OF_MISMATCH',e['id'],'Fabric owner/endpoint mismatch')
    for k,p in parents.items():
        if len(p)>1:flag('ERROR','MULTIPLE_PARENTS',k,'Ambiguous hierarchy parents')
    active=set();seen=set()
    def walk(n):
        if n in active:flag('ERROR','CONTAINMENT_CYCLE',n,'Containment cycle');return
        if n in seen:return
        active.add(n)
        for ch in children.get(n,[]):walk(ch)
        active.remove(n);seen.add(n)
    for n in by:walk(n)
    # SLC-003.1: EU/CU are canonical intent nodes in this same SDS graph.
    # Membership reuses CONTAINS; runtime state and architecture baselines
    # remain outside this product definition. This performs no writeback.
    if any(n['kind'] in ('ENGINEERING_UNIT', 'COMPOSITION_UNIT') for n in sds['nodes']):
        from engineering_units import check_canonical_units
        issues.extend(check_canonical_units(sds))
    endpoints={k:n for k,n in by.items() if n['kind']=='FABRIC_ENDPOINT'}
    routes=set()
    for n in endpoints.values():
        d=n['data']
        if d.get('role') not in ('HOST','DEVICE'):flag('ERROR','FABRIC_ROLE',n['id'],'Invalid HOST/DEVICE role')
        f=by.get(d.get('fabric_ref'))
        if not f or f['kind']!='FABRIC':flag('ERROR','FABRIC_REF',n['id'],'Undefined fabric')
        if not d.get('clock_port') or not d.get('reset_port'):
            flag('ERROR','FABRIC_DOMAIN_PORT_UNKNOWN',n['id'],'Fabric clock/reset port missing')
        if d.get('domain_binding')=='UNRESOLVED':
            flag('BLOCKER','DOMAIN_MAPPING_UNKNOWN',n['id'],'Fabric clock/reset ports not resolved to source/domain contracts')
    for e in sds['edges']:
        if e['kind']!='ROUTE_TO':continue
        a=endpoints.get(e['src']);b=endpoints.get(e['dst'])
        if not a or not b:flag('ERROR','ROUTE_ENDPOINT',e['id'],'Host/device missing');continue
        if a['data']['role']!='HOST' or b['data']['role']!='DEVICE':
            flag('ERROR','ROUTE_ROLE',e['id'],'Route must be HOST -> DEVICE')
        if a['data']['fabric_ref']!=b['data']['fabric_ref']:
            flag('ERROR','ROUTE_CROSS_FABRIC',e['id'],'Route endpoints belong to different fabrics')
        pair=(a['id'],b['id'])
        if pair in routes:flag('ERROR','DUPLICATE_ROUTE',e['id'],'Duplicate route')
        routes.add(pair)
        if (a['data'].get('clock_port')!=b['data'].get('clock_port') or
            a['data'].get('reset_port')!=b['data'].get('reset_port')):
            flag('BLOCKER','CROSSING_CONTEXT_UNRESOLVED',e['id'],'Crossing behavior not elaborated from complete sources')
    # Exact base matches can be checked without knowing extents; overlap cannot.
    windows=defaultdict(list)
    exact_bases=defaultdict(list)
    for n in sds['nodes']:
        if n['kind'] not in ('ADDRESS_ANCHOR','ADDRESS_REGION'):continue
        d=n['data'];s=by.get(d.get('space_ref'))
        if not s or s['kind']!='ADDRESS_SPACE':flag('ERROR','ADDRESS_SPACE_REF',n['id'],'Missing address-space object');continue
        base=d.get('base');size=d.get('size_bytes')
        if isinstance(base,bool) or not isinstance(base,int) or base<0:
            flag('ERROR','INVALID_ADDRESS_BASE',n['id'],'Base must be non-negative integer');continue
        exact_bases[(d['space_ref'],base)].append(n['id'])
        if size is None:
            flag('BLOCKER','ADDRESS_EXTENT_UNKNOWN',n['id'],'Known base is not sufficient to check overlap or full map')
        elif isinstance(size,bool) or not isinstance(size,int) or size<1:
            flag('ERROR','ADDRESS_SIZE',n['id'],'Size must be positive integer or explicit UNKNOWN')
        else:windows[d['space_ref']].append((base,base+size,n['id']))
    for (sp,base),members in exact_bases.items():
        if len(members)>1:flag('ERROR','DUPLICATE_ADDRESS_BASE',sp,f'0x{base:x}: {members}')
    for sp,v in windows.items():
        for i,a in enumerate(v):
            for b in v[i+1:]:
                if max(a[0],b[0])<min(a[1],b[1]):flag('ERROR','ADDRESS_OVERLAP',sp,f'{a[2]} overlaps {b[2]}')
    # Limited CSR schema checks; no claim of complete CSR import.
    for n in sds['nodes']:
        if n['kind']=='REGISTER':
            block=by.get(n['data'].get('block_ref'))
            if not block or block['kind']!='CSR_BLOCK':flag('ERROR','REGISTER_BLOCK_REF',n['id'],'Missing CSR block')
        if n['kind']=='FIELD':
            reg=by.get(n['data'].get('register_ref'))
            if not reg or reg['kind']!='REGISTER':flag('ERROR','FIELD_REGISTER_REF',n['id'],'Missing register')
    # Source pinning and readiness are explicit, never inferred from passing limited checks.
    for s in sds['source_catalog']:
        if not s['revision'] or not s['source_sha256']:
            flag('BLOCKER','SOURCE_NOT_PINNED',s['id'],'Full upstream revision and file bytes not pinned')
    for name,ready in sds['coverage'].items():
        if name not in ('scope',) and ready is False:
            flag('BLOCKER','COVERAGE_INCOMPLETE',name,'Explicitly unverified engineering coverage')
    if not sds['intake']:
        flag('BLOCKER','CUSTOMER_BASELINE_ABSENT','intake','No customer product authorization in public source demo')
    if sds['intake'] and not sds['intake']['approved']:
        flag('BLOCKER','CUSTOMER_BASELINE_NOT_APPROVED','intake','Intake data remains unapproved')
    return issues

def summary(sds,issues):
    kinds=defaultdict(int)
    for n in sds['nodes']:kinds[n['kind']]+=1
    errors=[x for x in issues if x['severity']=='ERROR'];blocks=[x for x in issues if x['severity']=='BLOCKER']
    return {'project_id':sds['project_id'],'revision':sds['revision'],'record_count':len(sds['intake']['records']) if sds['intake'] else 0,
            'node_count':len(sds['nodes']),'edge_count':len(sds['edges']),'kinds':dict(sorted(kinds.items())),
            'errors':len(errors),'blockers':len(blocks),'implementation_eligible':False,
            'dmc_dispatch':False,'sha256':sha(sds)}

def readable(sds,issues):
    r=summary(sds,issues)
    out=['# SILICANA — SDS v0.4 unified candidate review','',
         f"**Project:** `{r['project_id']}` | **SDS SHA-256:** `{r['sha256']}`",'',
         '**Scope:** ONE canonical typed candidate structure; not an approved SDS, complete OpenTitan import, or DMC compiler.','',
         f"**Intake records:** {r['record_count']} | **Architecture nodes:** {r['node_count']} | **Edges:** {r['edge_count']}",
         f"**Modeled errors:** {r['errors']} | **Readiness blockers:** {r['blockers']} | **Implementation allowed:** NO",'',
         '## Recorded architectural types','']
    for k,count in r['kinds'].items():out.append(f'- {k}: {count}')
    out+=['','## Distinct upstream sources and acceptance authority','']
    for src in sds['source_catalog']:
        out.append(f"- `{src['id']}` `{src['locator']}` — {src['verification']}; full source hash/commit: **UNKNOWN**")
    if sds['intake']:
        out.append('- Prior candidate intake record set **embedded inside this SDS**, with immutable record digest; customer acceptance: **NO**')
    out+=['','## Diagnostics (fail closed)','']
    for i in issues:out.append(f"- **{i['severity']} {i['code']}** `{i['where']}`: {i['detail']}")
    out+=['','## Signoff limitations','',
          'No upstream full-file hashes, selected source-only route coverage, missing pin and CSR inventory, unresolved clock/reset binding, missing technology/IP/PDK data and no independent review.','',
          'No autonomous engineering authorization, no DMC issuance, no GDS or foundry evidence.','']
    return '\n'.join(out)
