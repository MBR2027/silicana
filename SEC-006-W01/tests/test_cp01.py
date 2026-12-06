import hashlib,json,os,subprocess,sys,zipfile,concurrent.futures,threading,sqlite3
from pathlib import Path
import pytest
from w01 import Store,Denied,ROLES,FIXTURE,digest,canonical
from verify_legacy import run

@pytest.fixture
def store(tmp_path): return Store(tmp_path/'w01.sqlite')
@pytest.fixture
def archive(): return Path(os.environ['CORE_ARCHIVE']).resolve()
@pytest.fixture
def historical(archive):
    pin=json.loads(FIXTURE.read_bytes())['cp01_test_inputs']['historical_base']
    with zipfile.ZipFile(archive) as z: raw=z.read(pin['member'])
    assert digest(raw)==pin['sha256']
    return raw

def adversarial(raw):
    x=json.loads(raw); x['authorizations']={k:True for k in x.get('authorizations',{})}; x['authorizations'].update(customer_approved=True,dmc_dispatch=True,physical_release=True)
    x['maturity']='RELEASE_CANDIDATE'; x['evidence_registry']={'legacy-positive':{'status':'PASS'}}
    return canonical(x)

def proposal(s,suffix='1'):
    s.propose('p'+suffix,'genesis','A','structural annotation '+suffix,ROLES['propose'])
    s.review('r'+suffix,'p'+suffix,ROLES['review'])

def published(s):
    proposal(s); s.publish('s1','genesis','p1','r1',ROLES['publish'])

def test_CP01_01(store,historical):
    before=store.head(); raw=adversarial(historical)
    for item in (historical,raw):
        id=store.import_history(item); assert store.historical_bytes(id)==item; assert digest(item)==id
    v=store.view(); assert store.head()==before and len(v['historical'])==2
    assert v['authoritative_approvals']==v['acceptances']==v['leases']==0
    assert not v['b_events'] and not v['c_records']

def test_CP01_02(store):
    before=store.head(); store.event('ev',ROLES['produce'],'SYNTHETIC_TOOL_PASS')
    store.artifact('a',b'not qualified',ROLES['produce']); store.evidence('e','a',ROLES['produce'],'PASS')
    for actor in (ROLES['produce'],ROLES['accept']):
        with pytest.raises(Denied): store.propose('bad','genesis','A','bad',actor)
        with pytest.raises(Denied): store.publish('bad','genesis','p','r',actor)
    assert store.head()==before
    with pytest.raises(sqlite3.IntegrityError):
        with store.tx() as db: db.execute("UPDATE a_records SET body='bad' WHERE id='genesis'")

def test_CP01_03(store):
    proposal(store); assert store.head()[1]['maturity']['A']=='INTAKE'
    v=store.view(); assert v['a_records']['p1']['body']['maturity']=='DEFINED'; assert v['a_records']['r1']['body']['maturity']=='REVIEWED'
    with pytest.raises(Denied): store.publish('bad','genesis','p1','r1',ROLES['review'])
    store.publish('s1','genesis','p1','r1',ROLES['publish']); _,s=store.head()
    assert s['maturity']['A']=='BASELINED' and s['maturity']['C']=='INTAKE'
    assert not s['effective_product']; assert store.view()['leases']==0
    assert next(c for c in s['candidate']['contracts'] if c['id']=='CT-FAB')['status']=='BLOCKED'

def test_CP01_04(store):
    store.artifact('a',b'fixture bytes',ROLES['produce']); store.evidence('e','a',ROLES['produce'],'PASS'); before=store.view()['c_records']['e']
    with pytest.raises(Denied): store.evidence('e','a',ROLES['produce'],'FAIL')
    with pytest.raises(sqlite3.IntegrityError):
        with store.tx() as db: db.execute("DELETE FROM c_records WHERE id='e'")
    store.evidence('e2','a',ROLES['produce'],'FAIL',corrects='e'); v=store.view()
    assert v['c_records']['e']==before and v['c_records']['e2']['body']['corrects']=='e' and v['acceptances']==0

def test_CP01_05(store):
    with pytest.raises(Denied): store.evidence('e','missing',ROLES['produce'],'PASS')
    with pytest.raises(Denied): store.accept('missing',ROLES['accept'])
    store.artifact('a',b'not qualified',ROLES['produce']); store.evidence('e','a',ROLES['produce'],'PASS')
    with pytest.raises(Denied): store.assess('self','e',ROLES['produce'])
    with pytest.raises(Denied): store.accept('e',ROLES['produce'])
    store.assess('assessment','e',ROLES['accept'])
    with pytest.raises(Denied): store.accept('assessment',ROLES['accept'])
    assert store.view()['acceptances']==0 and store.view()['c_records']['assessment']['body']['disposition']=='BLOCKED_UNQUALIFIED_CRITERION'

def test_CP01_06(store,historical):
    id=store.import_history(adversarial(historical)); before=store.view()
    assert json.loads(store.historical_bytes(id))['maturity']=='RELEASE_CANDIDATE'
    for operation in (store.dispatch,store.release,store.grant):
        with pytest.raises(Denied): operation(id)
    assert store.view()==before

def test_CP01_07(store):
    proposal(store,'1'); proposal(store,'2'); barrier=threading.Barrier(2)
    def publish(i):
        s=Store(store.path); barrier.wait(timeout=10)
        try: s.publish('s'+i,'genesis','p'+i,'r'+i,ROLES['publish']); return 'won'
        except Denied: return 'rejected'
    with concurrent.futures.ThreadPoolExecutor(2) as pool: results=list(pool.map(publish,['1','2']))
    assert sorted(results)==['rejected','won']; v=store.view(); assert sum(r['body']['kind']=='snapshot' for r in v['a_records'].values())==2
    assert v['head'] in ('s1','s2') and v['authoritative_approvals']==0

def test_CP01_08(archive,capsys):
    run(archive); output=capsys.readouterr().out; print(output); assert '477 passed' in output

def test_CP01_09(store,historical,tmp_path):
    store.import_history(historical); published(store); store.event('ev',ROLES['produce'],'SYNTHETIC_TOOL_PASS'); store.artifact('a',b'fixture',ROLES['produce']); store.evidence('e','a',ROLES['produce'],'PASS'); store.assess('ass','e',ROLES['accept'])
    before=store.view(); backup=tmp_path/'checkpoint.sqlite'; store.backup(backup)
    output=subprocess.check_output([sys.executable,'-c','import json,sys; from w01 import Store; print(json.dumps(Store(sys.argv[1]).view(),sort_keys=True))',str(backup)],text=True)
    assert json.loads(output)==before and before['acceptances']==before['leases']==0
