"""Run with path to the original, extracted V0.8 project; never uses a real database."""
import os, sys, tempfile, subprocess, sqlite3
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
if len(sys.argv)!=2: raise SystemExit('Usage: python tests/upgrade_v08.py /path/to/workassist-v08')
old=Path(sys.argv[1]).resolve()
seed='''
from app.main import app
from fastapi.testclient import TestClient
import io
from PIL import Image
P='Upgrade-Test-1234'
with TestClient(app,headers={'X-WorkAssist':'1'}) as c:
 def login(name): assert c.post('/api/v1/login',json={'username':name,'password':P}).status_code==200
 login('redaktion')
 g=c.get('/api/v1/groups').json()[0]['id'];r=c.post('/api/v1/resources',json={'group_id':g,'name':'Upgrade Schraube','kind':'material','unit':'Stück'});assert r.status_code==201,r.text
 b=io.BytesIO();Image.new('RGB',(12,12),'green').save(b,'PNG')
 r=c.post('/api/v1/media?title=Upgradebild',headers={'Content-Type':'image/png'},content=b.getvalue());assert r.status_code==201,r.text
 a=r.json()['id']
 d={'code':'UPGRADE-1','title':'Material holen','category':'Montage','steps':[{'title':'Teil holen','simple':'Hole das Teil.','text':'Teil bereitstellen.','media':[{'asset_id':a,'description':'Grünes Teil'}]}]}
 r=c.post('/api/v1/instructions',json=d);assert r.status_code==201,r.text;v=r.json()['id']
 assert c.post(f'/api/v1/versions/{v}/submit',json={'revision':1}).status_code==200
 login('pruefung');assert c.post(f'/api/v1/versions/{v}/approve',json={'revision':2}).status_code==200;assert c.post(f'/api/v1/versions/{v}/publish',json={'revision':3}).status_code==200
 login('redaktion');assert c.post(f'/api/v1/versions/{v}/new-revision').status_code==200
 login('admin');g=c.get('/api/v1/groups').json()[0]['id'];r=c.post('/api/v1/workstations',json={'name':'Testtablet','group_id':g});assert r.status_code==201,r.text
'''
with tempfile.TemporaryDirectory(prefix='wa-upgrade-') as tmp:
 db=Path(tmp)/'upgrade.db';env={**os.environ,'DATABASE_URL':'sqlite:///'+str(db),'BOOTSTRAP_PASSWORD':'Upgrade-Test-1234','DEMO_DATA':'1','COOKIE_SECURE':'0'}
 def run(root,code): subprocess.run([sys.executable,'-c',code],cwd=root,env=env,check=True)
 run(old,seed)
 def snapshot():
  with sqlite3.connect(db) as c:
   tables=[r[0] for r in c.execute("select name from sqlite_master where type='table' order by name")]
   return {t:c.execute('select * from '+t+' order by rowid').fetchall() for t in tables}
 before=snapshot()
 run(ROOT,'from app.main import initialize; initialize(); initialize()')
 after=snapshot();assert all(after[t]==rows for t,rows in before.items());assert 'auth_attempts' in after and 'resource_catalog' in after
 with sqlite3.connect(db) as c: assert c.execute('pragma integrity_check').fetchone()[0]=='ok'
 print(f'Upgrade erfolgreich: {len(before)} bestehende Tabellen inkl. Medien, Revisionen, Konten und Arbeitsplatz unverändert.')
