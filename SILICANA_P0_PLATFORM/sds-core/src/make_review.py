"""Generate a READ-ONLY human view from the same canonical SDS JSON.
No distinct editable graph or inference engine is created by this report.
"""
import json,sys,html
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from unified_sds import validate,summary
ROOT=Path(__file__).resolve().parent.parent
p=ROOT/'fixtures/opentitan_unified_candidate.json'
x=json.loads(p.read_text());issues=validate(x);sm=summary(x,issues)
E=html.escape
hosts={n['id']:n for n in x['nodes'] if n['kind']=='FABRIC_ENDPOINT'}
rows=[]
for e in x['edges']:
    if e['kind']=='ROUTE_TO':
        a=hosts[e['src']];b=hosts[e['dst']]
        rows.append((a['name'],b['name'],a['data']['clock_port'],b['data']['clock_port'],e['source_refs'][0] if e['source_refs'] else 'UNKNOWN'))
routes=''.join('<tr>'+''.join('<td>'+E(str(v))+'</td>' for v in row)+'</tr>' for row in rows)
anchors=''.join('<tr><td>'+E(n['name'])+'</td><td>0x'+format(n['data']['base'],'08X')+'</td><td>UNKNOWN</td><td>Not proved</td></tr>' for n in x['nodes'] if n['kind']=='ADDRESS_ANCHOR')
source=''.join('<li>'+E(s['id'])+': '+E(s['locator'])+' — SOURCE COMMIT AND FILE HASH NOT PINNED</li>' for s in x['source_catalog'])
blockers=''.join('<tr><td>'+E(i['code'])+'</td><td>'+E(i['where'])+'</td><td>'+E(i['detail'])+'</td></tr>' for i in issues if i['severity']=='BLOCKER')
content=f'''<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>SILICANA SDS unified v0.4 candidate — Earl Grey excerpt</title><meta name="viewport" content="width=device-width,initial-scale=1"><style>body{{background:#f6f8fa;color:#18212f;font:15px/1.5 system-ui,sans-serif;max-width:1120px;margin:auto;padding:28px}}h1{{font-size:28px}}h2{{margin-top:28px}}.bar{{background:#102437;color:#fff;border-radius:12px;padding:24px}}.warning{{border-left:5px solid #b45309;background:#fff5e3;padding:13px 18px;margin:20px 0}}table{{width:100%;border-collapse:collapse;background:#fff;font-size:14px}}td,th{{padding:9px 12px;border-bottom:1px solid #d8e0e7;text-align:left}}th{{background:#e8edf2}}code{{overflow-wrap:anywhere}}.metric{{display:inline-block;padding:8px 18px;border-right:1px solid #526070}}</style></head><body><div class="bar"><h1>SILICANA · SDS v0.4</h1><h2>Unified source-linked architecture candidate</h2><div class="metric">{sm['node_count']} nodes</div><div class="metric">{sm['edge_count']} edges</div><div class="metric">{sm['errors']} modeled errors</div><div class="metric">{sm['blockers']} readiness blockers</div></div><div class="warning"><b>RESEARCH ONLY — NO IMPLEMENTATION AUTHORIZATION.</b> This is a manually curated, partial public OpenTitan architecture excerpt. It is not an automated full-source import, accepted customer SDS, validated complete memory map, or executable DMC.</div><h2>1. Source identity</h2><ul>{source}</ul><p>Canonical project: <code>{E(x['project_id'])}</code>. Revision: {sm['revision']}. SDS content hash: <code>{sm['sha256']}</code></p><h2>2. Modeled fabric routes (selected subset only)</h2><table><tr><th>Host</th><th>Device</th><th>Host clock port</th><th>Device clock port</th><th>Curated source</th></tr>{routes}</table><h2>3. Selected UART address anchors</h2><table><tr><th>Instance</th><th>Base address</th><th>Region size</th><th>Overlap validation</th></tr>{anchors}</table><h2>4. Explicit readiness blockers</h2><table><tr><th>Issue</th><th>Object</th><th>Why it matters</th></tr>{blockers}</table><h2>5. What remains</h2><p>Pin full OpenTitan commit and HJSON source bytes; ingest IP HJSON and complete architecture; resolve address extents, CSR fields, clocks/resets and crossings, pin inventory, DFT and technology/IP context. Independently compare selected facts with native OpenTitan topgen/tlgen. Only then advance SDS acceptance.</p><p><small>Generated read-only from <code>fixtures/opentitan_unified_candidate.json</code>. Never edited independently from the SDS model.</small></p></body></html>'''
out=ROOT/'reports/READABLE_ARCHITECTURE_REVIEW.html';out.write_text(content)
print(out, 'bytes',out.stat().st_size)
