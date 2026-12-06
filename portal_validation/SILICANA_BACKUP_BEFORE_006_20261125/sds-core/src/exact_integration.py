"""I2.6: opt-in, fail-closed scoped digital integration contract checks.

Uses existing canonical SDS nodes/edges, not another schema. This performs
structural consistency, NOT electrical / RTL / physical or rights qualification.
"""
from __future__ import annotations
from dataclasses import dataclass, asdict
from typing import Any, Dict, List

PROFILE = 'exact_digital_integration_v1'

@dataclass
class IntegrationFinding:
    node_id: str
    area: str
    severity: str
    message: str


def _s(x):
    return isinstance(x, str) and bool(x.strip())


def _num(x):
    return isinstance(x, int) and not isinstance(x, bool) and x >= 0


def evaluate_exact_integration(sds: Dict[str, Any], scope_node_ids: List[str]) -> List[IntegrationFinding]:
    nodes = {n['id']: n for n in sds.get('nodes', [])}
    edges = sds.get('edges', [])
    sources = {s.get('id') for s in sds.get('source_catalog', []) if isinstance(s, dict)}
    findings: List[IntegrationFinding] = []

    def record(nid, area, errors):
        for error in errors:
            findings.append(IntegrationFinding(nid, area, 'BLOCKER', error))
        if not errors:
            findings.append(IntegrationFinding(nid, area, 'SPECIFIED', 'Declared structural consistency only; independent qualification pending'))

    def matches(kind, a, b):
        return any(e.get('kind') == kind and e.get('src') == a and e.get('dst') == b for e in edges)

    for nid in sorted(set(scope_node_ids)):
        n = nodes.get(nid)
        if n is None:
            continue  # existing scope validation governs nonexistent nodes
        data = n.get('data') or {}
        profile = data.get('integration_contract_profile')
        if profile is None:
            continue
        if profile != PROFILE or n.get('kind') not in ('BLOCK','SUBSYSTEM'):
            record(nid, 'integration_profile', [f'Unsupported integration profile/kind: {profile} on {n.get("kind")}'])
            continue
        contract = data.get('exact_integration_contract')
        if not isinstance(contract, dict):
            record(nid, 'integration_profile', ['exact_integration_contract object required'])
            continue
        expected = {'required_port_ids','ip_instance_ids','clock_domain_ref',
                    'reset_domain_ref','address_region_ids','address_map_policy'}
        unknown = set(contract)-expected
        if unknown:
            record(nid,'integration_profile',[f'Unsupported integration contract keys: {sorted(unknown)}'])
        # IP binding pinned to exact contract object and reference to an actual
        # imported supplier/license source, not just BOUND status.
        errors=[]
        ids = contract.get('ip_instance_ids')
        if not isinstance(ids, list):
            errors.append('ip_instance_ids must be explicit, may be empty for IP-free subsystem')
            ids=[]
        if len(ids)!=len(set(ids)):
            errors.append('duplicate IP instance in integration inventory')
        actual = sorted(e.get('dst') for e in edges if e.get('kind')=='CONTAINS' and e.get('src')==nid
                        and nodes.get(e.get('dst'),{}).get('kind')=='IP_INSTANCE')
        if sorted(ids)!=actual:
            errors.append('ip_instance_ids must equal actual contained IP inventory')
        for ip_id in ids:
            ip=nodes.get(ip_id,{})
            d=ip.get('data') or {}
            cref=d.get('contract_ref')
            cnode=nodes.get(cref, {})
            cd=cnode.get('data') or {}
            if ip.get('kind')!='IP_INSTANCE' or cnode.get('kind')!='IP_CONTRACT':
                errors.append(f'{ip_id}: missing typed IP_INSTANCE/IP_CONTRACT link')
                continue
            if not all(_s(cd.get(k)) for k in ('vendor','version','configuration','rights_source_ref','views_manifest_sha256')):
                errors.append(f'{ip_id}: IP contract must pin vendor/version/configuration, rights source and views digest')
            if cd.get('rights_source_ref') not in sources:
                errors.append(f'{ip_id}: rights_source_ref must refer to a cataloged supplier/license source')
            digest=cd.get('views_manifest_sha256','')
            if not (isinstance(digest,str) and len(digest)==64 and all(x in '0123456789abcdefABCDEF' for x in digest)):
                errors.append(f'{ip_id}: views_manifest_sha256 must be a SHA-256 hex digest')
            if not _s(d.get('vendor')) or not _s(d.get('version')) or (d.get('vendor'),d.get('version'))!=(cd.get('vendor'),cd.get('version')):
                errors.append(f'{ip_id}: nominated instance vendor/version conflicts with pinned IP contract')
        record(nid,'ip_qualified_definition',errors)

        errors=[]
        ports=contract.get('required_port_ids')
        if not isinstance(ports,list) or not ports:
            errors.append('required_port_ids must be a nonempty, complete inventory')
            ports=[]
        if len(ports)!=len(set(ports)):
            errors.append('duplicate port in interface inventory')
        owned={pid for pid,p in nodes.items() if p.get('kind')=='PORT' and (p.get('data') or {}).get('parent')==nid}
        if set(ports)!=owned:
            errors.append('required_port_ids must equal locally owned PORT inventory')
        for pid in ports:
            p=nodes.get(pid,{})
            pd=p.get('data') or {}
            if p.get('kind')!='PORT' or pd.get('parent')!=nid:
                errors.append(f'{pid}: port must be typed PORT owned by {nid}')
                continue
            if not _s(pd.get('protocol')) or pd.get('direction') not in ('IN','OUT','INOUT') or not _num(pd.get('width_bits')) or pd.get('width_bits')==0:
                errors.append(f'{pid}: missing protocol, valid direction or positive width_bits')
                continue
            attached=[e for e in edges if e.get('kind')=='CONNECTS_TO' and (e.get('src')==pid or e.get('dst')==pid)
                      and nodes.get(e.get('dst') if e.get('src')==pid else e.get('src'),{}).get('kind')=='PORT']
            if len(attached)!=1:
                errors.append(f'{pid}: expected one real PORT-to-PORT connection, got {len(attached)}')
                continue
            e=attached[0]
            peer=nodes[e['dst'] if e['src']==pid else e['src']]
            pd2=peer.get('data') or {}
            if not _s(pd2.get('protocol')) or pd2.get('protocol')!=pd.get('protocol') or pd2.get('width_bits')!=pd.get('width_bits'):
                errors.append(f'{pid}: peer protocol/width mismatch')
            if pd['direction']=='OUT' and pd2.get('direction') not in ('IN','INOUT'):
                errors.append(f'{pid}: OUT requires IN/INOUT peer')
            if pd['direction']=='IN' and pd2.get('direction') not in ('OUT','INOUT'):
                errors.append(f'{pid}: IN requires OUT/INOUT peer')
            if not _s(pd2.get('parent')) or pd2['parent'] not in nodes:
                errors.append(f'{pid}: peer lacks existing owner')
        record(nid,'interfaces',errors)

        errors=[]
        for area,field,edge_kind,node_kind in (
            ('clock','clock_domain_ref','CLOCKED_BY','CLOCK_DOMAIN'),
            ('reset','reset_domain_ref','RESET_BY','RESET_DOMAIN')):
            ref=contract.get(field)
            if not _s(ref) or nodes.get(ref,{}).get('kind')!=node_kind or not matches(edge_kind,nid,ref):
                errors.append(f'{area}: {field} must point to typed {node_kind} with {edge_kind} edge from scoped object')
        record(nid,'clock_reset_domains',errors)

        errors=[]
        regions=contract.get('address_region_ids')
        policy=contract.get('address_map_policy')
        if not isinstance(regions,list):
            errors.append('address_region_ids must be explicit; empty only with documented NO_MAP policy')
            regions=[]
        if policy not in ('NO_MAP','MAPPED'):
            errors.append('address_map_policy must be MAPPED or NO_MAP')
        if (policy=='NO_MAP' and regions) or (policy=='MAPPED' and not regions):
            errors.append('address region inventory and declared mapping policy disagree')
        if len(regions)!=len(set(regions)):
            errors.append('duplicate address region IDs')
        owned={x for x,v in nodes.items() if v.get('kind')=='ADDRESS_REGION' and (v.get('data') or {}).get('owner')==nid}
        if set(regions)!=owned:
            errors.append('address_region_ids must equal owned address inventory')
        ranges=[]
        for rid in regions:
            r=nodes.get(rid,{})
            rd=r.get('data') or {}
            if r.get('kind')!='ADDRESS_REGION' or rd.get('owner')!=nid:
                errors.append(f'{rid}: missing typed owned ADDRESS_REGION')
                continue
            base,size=rd.get('base'),rd.get('size_bytes')
            if not _num(base) or not _num(size) or size==0 or base%size!=0:
                errors.append(f'{rid}: base/size must be nonnegative, positive and aligned')
            else:
                ranges.append((base,base+size,rid))
            if not _s(rd.get('access')) or not _s(rd.get('csr_definition_ref')) or rd.get('csr_definition_ref') not in nodes:
                errors.append(f'{rid}: explicit access/CSR definition reference required')
        ranges.sort()
        for (_,end,left),(start,_,right) in zip(ranges,ranges[1:]):
            if start<end:
                errors.append(f'ADDRESS_OVERLAP between {left} and {right}')
        record(nid,'address_map',errors)
    return findings
