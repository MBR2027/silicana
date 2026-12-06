import hashlib,json,os,sys,tempfile,zipfile,subprocess,re
from pathlib import Path
ROOT=Path(__file__).resolve().parent
EXPECTED='ec8df0983046fa259a042f7d9ddc6d0998fab692d9d7163aff5aef6a0ae9d0e4'
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def run(archive):
    archive=Path(archive).resolve()
    if sha(archive)!=EXPECTED: raise RuntimeError('wrong frozen archive')
    inventory=json.loads((ROOT/'fixtures/CORE_FILE_INVENTORY.json').read_text())
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(archive) as z: z.extractall(tmp)
        base=Path(tmp)/'sds_v1_work'; core=base/'sds-core'
        def verify():
            for name,h in inventory.items():
                if sha(base/name)!=h: raise RuntimeError('frozen file changed: '+name)
        verify()
        env=dict(os.environ,PYTHONPATH=str(core/'src'),PYTHONDONTWRITEBYTECODE='1')
        p=subprocess.run([sys.executable,'-m','pytest','-q','-p','no:cacheprovider','tests'],cwd=core,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True)
        print(p.stdout,end=''); verify()
        if p.returncode or not re.search(r'\b477 passed\b',p.stdout) or re.search(r'\b\d+ (?:skipped|xfailed|xpassed)\b',p.stdout): raise RuntimeError('legacy lane not green')
    print(f'Frozen archive and {len(inventory)} inventoried files verified before and after.')
if __name__=='__main__': run(sys.argv[1])
