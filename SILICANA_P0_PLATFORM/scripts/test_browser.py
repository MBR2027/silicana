"""Real headless browser E2E against a loopback FastAPI server and isolated research DB."""
import hashlib,json,os,socket,subprocess,sys,tempfile,time
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
PARENT=ROOT/'sds-core/SW1_PARENT.json'
BEFORE=hashlib.sha256(PARENT.read_bytes()).hexdigest()
def freeport():
 s=socket.socket();s.bind(('127.0.0.1',0));p=s.getsockname()[1];s.close();return p
with tempfile.TemporaryDirectory() as tmp:
 db=Path(tmp)/'browser.sqlite3';port=freeport()
 env=os.environ.copy();env.update(SILICANA_MODE='internal',SILICANA_DB_URL='sqlite:///'+str(db),PYTHONPATH=str(ROOT/'services/api')+os.pathsep+str(ROOT/'sds-core/src'))
 subprocess.run([sys.executable,'scripts/db_migrate.py'],env=env,cwd=ROOT,check=True,capture_output=True)
 def launch():return subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--app-dir','services/api','--host','127.0.0.1','--port',str(port)],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
 def ready():
  for _ in range(50):
   try:
    with urlopen('http://127.0.0.1:'+str(port)+'/api/v1/health',timeout=1) as response:
     if response.status==200:return
   except Exception:time.sleep(.15)
  raise RuntimeError('Server never ready')
 server=launch()
 try:
  ready()
  with sync_playwright() as pw:
   browser=pw.chromium.launch(headless=True,executable_path='/usr/bin/chromium',args=['--no-sandbox'])
   page=browser.new_page(viewport={'width':1400,'height':900})
   page.goto(f'http://127.0.0.1:{port}/',wait_until='domcontentloaded')
   page.get_by_text('SW-1 / Single Die').wait_for(timeout=15000)
   assert '26 real SDS nodes' in page.locator('body').inner_text()
   page.get_by_role('tab',name='Propose change').click()
   page.get_by_text('Proposed node name').locator('..').locator('input').fill('Ingress Browser E2E Candidate')
   page.get_by_text('Engineering rationale').locator('..').locator('textarea').fill('Browser end-to-end test of durable proposal')
   page.get_by_role('button',name='Validate and record proposal').click()
   page.get_by_text('Canonical SDS unchanged.',exact=False).wait_for(timeout=15000)
   page.get_by_text('Ingress Browser E2E Candidate').wait_for()
   first=page.locator('.proposal-row').count()
   assert first==1,first
   # Stop server, start a fresh process against identical DB and reload browser.
   server.terminate();server.wait(timeout=8)
   server=launch();ready()
   page.reload(wait_until='domcontentloaded')
   page.get_by_text('SW-1 / Single Die').wait_for(timeout=15000)
   page.get_by_role('tab',name='Evidence history').click()
   page.get_by_text('Ingress Browser E2E Candidate').wait_for(timeout=15000)
   assert page.locator('.proposal-row').count()==1
   browser.close()
  assert BEFORE==hashlib.sha256(PARENT.read_bytes()).hexdigest()
  print('BROWSER_E2E_PASS: real SW-1 load, scope, proposal, persisted event, server restart, reload, parent unchanged')
 except Exception:
  if server.poll() is None:server.terminate()
  print('SERVER_STDERR:',server.stderr.read().decode()[-2000:])
  raise
 finally:
  if server.poll() is None:server.terminate();server.wait(timeout=8)
