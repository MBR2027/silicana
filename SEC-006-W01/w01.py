"""W01 checkpoint runtime. Local synthetic harness only; no production authority."""
import hashlib, json, sqlite3
from contextlib import contextmanager
from pathlib import Path

class Denied(RuntimeError): pass

def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(',', ':'), allow_nan=False).encode()

def digest(x): return hashlib.sha256(x).hexdigest()

FIXTURE = Path(__file__).parent / 'fixtures/REF_SOC_01.json'
ROLES = {'propose':'test-proposer','review':'test-reviewer','publish':'test-publisher',
         'produce':'test-producer','accept':'test-acceptor'}
TABLES = ('historical','a_records','b_events','c_records')

class Store:
    """One SQLite transaction boundary, separate append-only logical stores.
    Caller names are synthetic labels, NOT authenticated identities. DB access is trusted.
    """
    def __init__(self, path):
        self.path = str(path)
        with self.tx() as db:
            for table in TABLES:
                db.execute(f'CREATE TABLE IF NOT EXISTS {table}(id TEXT PRIMARY KEY, body BLOB NOT NULL, sha TEXT NOT NULL)')
                for op in ('UPDATE','DELETE'):
                    db.execute(f"CREATE TRIGGER IF NOT EXISTS {table}_{op} BEFORE {op} ON {table} BEGIN SELECT RAISE(ABORT, 'immutable'); END")
            db.execute('CREATE TABLE IF NOT EXISTS a_head(singleton INTEGER PRIMARY KEY CHECK(singleton=1), id TEXT NOT NULL REFERENCES a_records(id))')
            if not db.execute('SELECT 1 FROM a_head').fetchone():
                fixture = json.loads(FIXTURE.read_bytes())
                self._insert(db,'a_records','genesis',{'kind':'snapshot','parent':None,'candidate':fixture['plane_a'],'maturity':fixture['plane_a']['maturity_projection'],'synthetic_only':True,'effective_product':False})
                db.execute("INSERT INTO a_head VALUES(1,'genesis')")
    @contextmanager
    def tx(self):
        db=sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.execute('PRAGMA foreign_keys=ON')
        db.execute('PRAGMA recursive_triggers=ON')
        try:
            db.execute('BEGIN IMMEDIATE'); yield db; db.commit()
        except BaseException:
            db.rollback(); raise
        finally: db.close()
    @staticmethod
    def _role(role, actor):
        if ROLES[role]!=actor: raise Denied('synthetic role mismatch')
    @staticmethod
    def _insert(db, table, id, value):
        body=canonical(value)
        if db.execute(f'SELECT 1 FROM {table} WHERE id=?',(id,)).fetchone(): raise Denied('immutable identity already exists')
        db.execute(f'INSERT INTO {table} VALUES(?,?,?)',(id,body,digest(body)))
    @staticmethod
    def _get(db, table, id):
        row=db.execute(f'SELECT body,sha FROM {table} WHERE id=?',(id,)).fetchone()
        if not row or digest(row[0])!=row[1]: raise Denied('missing or corrupt record')
        return json.loads(row[0])
    def _head(self, db):
        id=db.execute('SELECT id FROM a_head').fetchone()[0]
        return id,self._get(db,'a_records',id)
    def head(self):
        with self.tx() as db: return self._head(db)
    def import_history(self, raw):
        value=json.loads(raw)
        if not isinstance(value,dict): raise Denied('expected historical object')
        id=digest(raw)
        with self.tx() as db:
            if not db.execute('SELECT 1 FROM historical WHERE id=?',(id,)).fetchone():
                self._insert(db,'historical',id,{'raw_hex':raw.hex(),'origin':'HISTORICAL_NON_AUTHORITATIVE'})
        return id
    def historical_bytes(self,id):
        with self.tx() as db:
            raw=bytes.fromhex(self._get(db,'historical',id)['raw_hex'])
            if digest(raw)!=id: raise Denied('historical digest mismatch')
            return raw
    def propose(self,id,parent,scope,annotation,actor):
        self._role('propose',actor)
        if scope!='A' or not isinstance(annotation,str) or not annotation: raise Denied('only bounded structural scope A annotation supported')
        with self.tx() as db:
            if self._head(db)[0]!=parent: raise Denied('stale parent')
            self._insert(db,'a_records',id,{'kind':'proposal','parent':parent,'scope':scope,'contract':'CT-FAB','annotation':annotation,'actor':actor,'maturity':'DEFINED','synthetic_only':True})
    def review(self,id,proposal,actor):
        self._role('review',actor)
        with self.tx() as db:
            p=self._get(db,'a_records',proposal)
            if p['kind']!='proposal' or p['actor']==actor or self._head(db)[0]!=p['parent']: raise Denied('invalid review')
            self._insert(db,'a_records',id,{'kind':'review','proposal':proposal,'proposal_sha':digest(canonical(p)),'actor':actor,'maturity':'REVIEWED','scope':p['scope'],'synthetic_only':True})
    def publish(self,id,expected_parent,proposal,review,actor):
        self._role('publish',actor)
        with self.tx() as db:
            parent,s=self._head(db)
            if parent!=expected_parent: raise Denied('stale parent')
            p=self._get(db,'a_records',proposal); r=self._get(db,'a_records',review)
            if p['kind']!='proposal' or r['kind']!='review' or p['parent']!=parent or r['proposal']!=proposal or r['proposal_sha']!=digest(canonical(p)) or len({actor,p['actor'],r['actor']})!=3: raise Denied('invalid publication authority')
            s['parent']=parent; s['proposal']=proposal; s['review']=review; s['actor']=actor
            s['maturity'][p['scope']]='BASELINED'; s['candidate']['maturity_projection'][p['scope']]='BASELINED'
            s['candidate']['contracts']=[dict(c,structural_test_annotation=p['annotation']) if c['id']==p['contract'] else c for c in s['candidate']['contracts']]
            self._insert(db,'a_records',id,s)
            db.execute('UPDATE a_head SET id=? WHERE singleton=1',(id,))
    def event(self,id,actor,kind):
        self._role('produce',actor)
        if kind not in ('SYNTHETIC_TOOL_PASS','SYNTHETIC_TOOL_FAIL'): raise Denied('unsupported event')
        with self.tx() as db: self._insert(db,'b_events',id,{'actor':actor,'kind':kind,'snapshot':self._head(db)[0],'synthetic_only':True,'lease':None})
    def artifact(self,id,raw,actor):
        self._role('produce',actor)
        with self.tx() as db: self._insert(db,'c_records',id,{'kind':'artifact','raw_hex':raw.hex(),'content_sha':digest(raw),'snapshot':self._head(db)[0],'producer':actor,'synthetic_only':True})
    def evidence(self,id,artifact,actor,result,corrects=None):
        self._role('produce',actor)
        if result not in ('PASS','FAIL','INCONCLUSIVE'): raise Denied('unknown result')
        with self.tx() as db:
            a=self._get(db,'c_records',artifact)
            if a['kind']!='artifact' or digest(bytes.fromhex(a['raw_hex']))!=a['content_sha']: raise Denied('invalid artifact')
            if corrects is not None:
                old=self._get(db,'c_records',corrects)
                if old['kind']!='evidence' or old['artifact']!=artifact: raise Denied('invalid correction')
            self._insert(db,'c_records',id,{'kind':'evidence','artifact':artifact,'artifact_sha':a['content_sha'],'snapshot':a['snapshot'],'producer':actor,'criterion':'OB-FAB','result':result,'corrects':corrects,'synthetic_only':True})
    def assess(self,id,evidence,actor):
        self._role('accept',actor)
        with self.tx() as db:
            e=self._get(db,'c_records',evidence)
            if e['kind']!='evidence' or e['producer']==actor: raise Denied('invalid assessment')
            self._get(db,'c_records',e['artifact'])
            self._insert(db,'c_records',id,{'kind':'assessment','evidence':evidence,'snapshot':e['snapshot'],'actor':actor,'disposition':'BLOCKED_UNQUALIFIED_CRITERION','synthetic_only':True})
    def accept(self,assessment,actor):
        self._role('accept',actor)
        with self.tx() as db:
            a=self._get(db,'c_records',assessment)
            if a['kind']!='assessment': raise Denied('assessment required')
            raise Denied('W01 cannot establish authoritative engineering acceptance')
    def dispatch(self,*args,**kwargs): raise Denied('W04/W05 not implemented')
    def release(self,*args,**kwargs): raise Denied('W06 not implemented')
    def grant(self,*args,**kwargs): raise Denied('W04 not implemented')
    def view(self):
        with self.tx() as db:
            result={}
            for t in TABLES:
                result[t]={id:{'body':self._get(db,t,id),'sha256':sha} for id,sha in db.execute(f'SELECT id,sha FROM {t} ORDER BY id')}
            result['head']=self._head(db)[0]
            result['authoritative_approvals']=0; result['acceptances']=0; result['leases']=0
            result['dispatch_enabled']=False; result['release_enabled']=False
            return result
    def backup(self,destination):
        with sqlite3.connect(self.path) as src, sqlite3.connect(str(destination)) as dst: src.backup(dst)
