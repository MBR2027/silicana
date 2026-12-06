"""I2.7: bounded source-backed canonical SDS conformance assessment.

No external retrieval, inferential promotion, or production authentication.
A digest of an excerpt is NOT an upstream-commit pin. Unknown coverage blocks
full source qualification regardless of how many local comparisons match.
"""
from __future__ import annotations
import copy
import hashlib
from typing import Any, Dict, List
from engineering import sha256_hex


class SourceConformanceError(ValueError):
    pass


def evaluate_source_conformance(sds: Dict[str, Any], excerpt: Dict[str, Any], *,
                                excerpt_bytes: bytes | None = None,
                                expected_excerpt_sha256: str | None = None) -> Dict[str, Any]:
    """Read-only comparison of the preserved OpenTitan curated excerpt and SDS.

    Evidence claims are separated:
      - excerpt integrity: independently hashed bytes of the supplied local file;
      - source identity: pin + digest of actual upstream source files (NOT available
        in the historical fixture);
      - fidelity: exact matching of the explicitly curated claims only;
      - coverage: whether omitted domains prohibit full-chip completeness.
    """
    source = copy.deepcopy(sds)
    proof = copy.deepcopy(excerpt)
    issues: List[Dict[str, str]] = []
    def issue(code, detail):
        issues.append({'code': code, 'detail': str(detail)})

    if not isinstance(sds, dict) or not isinstance(excerpt, dict):
        raise SourceConformanceError('SDS and excerpt must be objects')
    if expected_excerpt_sha256 is not None:
        if not isinstance(excerpt_bytes, bytes):
            raise SourceConformanceError('Excerpt bytes are required to check a declared SHA-256 pin')
        actual = hashlib.sha256(excerpt_bytes).hexdigest()
        if actual != expected_excerpt_sha256:
            issue('EXCERPT_DIGEST_MISMATCH', 'Supplied local excerpt bytes differ from expected digest')
    else:
        issue('EXCERPT_UNPINNED', 'No independently checked local excerpt digest supplied')
    if proof.get('fixture_kind') != 'MANUALLY_TRANSCRIBED_UPSTREAM_EXCERPT_NOT_FULL_IMPORT':
        issue('FIXTURE_CLASSIFICATION', 'This bounded comparator only accepts the explicitly curated excerpt')

    catalog = {item.get('id'): item for item in source.get('source_catalog', []) if isinstance(item, dict)}
    ref_sources = {item.get('id'): item for item in proof.get('sources', []) if isinstance(item, dict)}
    for sid in sorted(ref_sources):
        entry, external = catalog.get(sid, {}), ref_sources[sid]
        if not entry or entry.get('locator') != external.get('url'):
            issue('SOURCE_LOCATOR_MISMATCH', sid)
        if not (entry.get('revision') and entry.get('source_sha256') and external.get('source_sha256')
                and entry['source_sha256'] == external['source_sha256']):
            issue('UPSTREAM_SOURCE_UNPINNED', f'{sid}: no verified revision and source bytes hash')
        if entry.get('verification') == 'CURATED_EXCERPT_ONLY':
            issue('UPSTREAM_SOURCE_NOT_INDEPENDENTLY_PARSED', sid)

    nodes = {n.get('id'): n for n in source.get('nodes', []) if isinstance(n, dict)}
    edges = source.get('edges', [])
    matched = []
    def check(nid, kind, expected_key=None, expected=None, source_id=None):
        n = nodes.get(nid)
        if n is None or n.get('kind') != kind:
            issue('MISSING_OR_INCORRECT_NODE', f'{nid}: expected {kind}')
            return
        if source_id and source_id not in (n.get('source_refs') or []):
            issue('SOURCE_TRACE_MISMATCH', f'{nid}: missing {source_id}')
        if expected_key and (n.get('data') or {}).get(expected_key) != expected:
            issue('SOURCE_VALUE_MISMATCH', f'{nid}.{expected_key}: expected {expected!r}')
        else:
            matched.append(nid)

    product = proof.get('product') or {}
    check('SOC:EARLGREY', 'PRODUCT', source_id=product.get('source'))
    if nodes.get('SOC:EARLGREY', {}).get('name') != product.get('name'):
        issue('SOURCE_VALUE_MISMATCH', 'Product name differs from preserved excerpt')
    for pd in proof.get('power_domains', []):
        check('PD:'+pd['name'], 'POWER_DOMAIN', source_id=pd['source'])
    for clk in proof.get('clock_sources', []):
        check('SRC_CLK:'+clk['name'], 'CLOCK_SOURCE','frequency_hz',clk['freq_hz'],clk['source'])
    for anchor in proof.get('address_anchors', []):
        nid = 'BASE:'+anchor['name']
        n = nodes.get(nid)
        if n is None:
            issue('MISSING_OR_INCORRECT_NODE',nid)
        else:
            if n.get('kind') != 'ADDRESS_ANCHOR' or anchor['source'] not in (n.get('source_refs') or []):
                issue('SOURCE_TRACE_MISMATCH',nid)
            else:
                base = (n.get('data') or {}).get('base')
                if isinstance(base,int): base = hex(base)
                if str(base).lower() != anchor['base'].lower():
                    issue('SOURCE_VALUE_MISMATCH', f'{nid}: address anchor mismatch')
                else: matched.append(nid)
    fabric = proof.get('fabric') or {}
    for ep in fabric.get('endpoints', []):
        nid='EP:'+ep['name']
        n=nodes.get(nid)
        if not n or n.get('kind')!='FABRIC_ENDPOINT':
            issue('MISSING_OR_INCORRECT_NODE',nid)
        elif (n.get('data') or {}).get('role') != ep['role']:
            issue('SOURCE_VALUE_MISMATCH',f'{nid}: fabric endpoint role')
        else: matched.append(nid)
    for route in fabric.get('selected_routes', []):
        src, dst = 'EP:'+route['host'],'EP:'+route['device']
        if not any(e.get('kind') == 'ROUTE_TO' and e.get('src')==src and e.get('dst')==dst for e in edges):
            issue('SOURCE_ROUTE_MISMATCH',f'{src} -> {dst}')
        else: matched.append(f'{src} -> {dst}')

    required = ('topology_complete','pins_complete','address_map_complete','csr_complete',
                'clock_reset_complete','ip_qualification_complete')
    missing_domains = [k for k in required if source.get('coverage',{}).get(k) is not True]
    if missing_domains:
        issue('PARTIAL_ENGINEERING_COVERAGE', ', '.join(missing_domains))
    if source.get('coverage',{}).get('scope') != 'FULL_UPSTREAM_IMPORT':
        issue('NOT_FULL_UPSTREAM_IMPORT','Historical example is curated and must not become qualified upstream import')
    findings = sorted(issues,key=lambda x:(x['code'],x['detail']))
    result = {'format':'silicana-i27-source-conformance-v0.1',
              'project_id':source.get('project_id'),'revision':source.get('revision'),
              'local_excerpt_sha256':hashlib.sha256(excerpt_bytes).hexdigest() if isinstance(excerpt_bytes,bytes) else None,
              'matched_excerpt_claims':sorted(matched),'findings':findings,
              'coverage_unknown_or_incomplete':missing_domains,
              'fully_qualified':not findings,
              'source_status':'CURATED_PARTIAL_EXCERPT_NOT_UPSTREAM_QUALIFIED',
              'limitations':'No upstream commit SHA, real upstream file digests, complete topgen/tlgen equivalence, RTL/EDA or physical validation.'}
    result['report_digest']=sha256_hex(result)
    return result


def verify_source_bundle(manifest: Dict[str, Any], blobs: Dict[str, bytes]) -> Dict[str, Any]:
    """Verify supplied exact bytes against revision-pinned source manifest.

    This is a byte-integrity check, NOT upstream authenticity. Immutable upstream
    commit provenance still requires independently obtained trusted identity.
    Never fetches remote code or trusts unpinned master-branch URLs.
    """
    if not isinstance(manifest, dict) or not isinstance(blobs,dict):
        raise SourceConformanceError('Manifest and supplied file blobs are required')
    findings=[]; verified=[]
    entries=manifest.get('sources')
    if not isinstance(entries,list) or not entries:
        raise SourceConformanceError('Nonempty source manifest required')
    seen=set()
    for entry in entries:
        if not isinstance(entry,dict):
            raise SourceConformanceError('Manifest entries must be objects')
        sid=entry.get('id'); name=entry.get('path'); expected=entry.get('sha256'); commit=entry.get('commit')
        if not isinstance(sid,str) or not sid or sid in seen:
            raise SourceConformanceError('Unique nonempty source IDs required')
        seen.add(sid)
        if not isinstance(name,str) or not name or name.startswith('/') or '..' in name.split('/'):
            findings.append({'id':sid,'code':'BAD_SOURCE_PATH'})
            continue
        if (not isinstance(commit,str) or len(commit)!=40
                or any(c not in '0123456789abcdefABCDEF' for c in commit)):
            findings.append({'id':sid,'code':'UPSTREAM_COMMIT_NOT_PINNED'})
        if (not isinstance(expected,str) or len(expected)!=64
                or any(c not in '0123456789abcdefABCDEF' for c in expected)):
            findings.append({'id':sid,'code':'SOURCE_DIGEST_NOT_PINNED'})
        if name not in blobs or not isinstance(blobs[name],bytes):
            findings.append({'id':sid,'code':'SOURCE_BYTES_MISSING'})
        elif isinstance(expected,str) and hashlib.sha256(blobs[name]).hexdigest().lower()!=expected.lower():
            findings.append({'id':sid,'code':'SOURCE_DIGEST_MISMATCH'})
        elif name in blobs and isinstance(expected,str):
            verified.append(sid)
    return {'format':'silicana-i27-source-bundle-integrity-v0.1',
            'byte_digest_verified_ids':sorted(verified),
            'findings':sorted(findings,key=lambda f:(f['id'],f['code'])),
            'bundle_complete':not findings and len(verified)==len(entries),
            'not_proven':'Repository commit authenticity, licensing and actual imported semantics require independent validation.'}
