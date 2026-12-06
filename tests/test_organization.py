import os, io, tempfile
from pathlib import Path
os.environ.setdefault("DATABASE_URL","sqlite:///"+str(Path(tempfile.mkdtemp())/"org.db"))
os.environ.setdefault("BOOTSTRAP_PASSWORD","Test-Only-12345")
os.environ.setdefault("DEMO_DATA","1")
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app, engine, sessions, devices, LEGACY, digest
from sqlalchemy import update
P=os.environ.get('BOOTSTRAP_PASSWORD','Test-Only-12345')
H={'X-WorkAssist':'1'}
def test_group_and_device_boundaries():
 with TestClient(app,headers=H) as c, TestClient(app,headers=H) as tablet:
  def get(p): return c.get('/api/v1/'+p)
  def post(p,d=None): return c.post('/api/v1/'+p,json=d)
  def patch(p,d): return c.patch('/api/v1/'+p,json=d)
  def login(name):
   c.post('/api/v1/logout'); r=post('login',{'username':name,'password':P}); assert r.status_code==200,r.text;return r.json()
  def created(r): assert r.status_code==201,r.text;return r.json()['id']
  login('admin'); site=created(post('sites',{'name':'V07 Standort'})); group=created(post('groups',{'site_id':site,'department':'Industrie','name':'V07 Montage'})); other=created(post('groups',{'site_id':site,'department':'Büro','name':'V07 Büro'})); profile=created(post('profiles',{'name':'V07 Gross','language':'normal','size':'xl','mode':'checklist','speech':False}));
  for name,role,gs in [('v7editor','editor',[group,other]),('v7review','reviewer',[group]),('v7worker','player',[group]),('v7other','player',[other]),('v7outsider','editor',[other])]:
   i=created(post('users',{'username':name,'password':P,'role':role,'group_ids':gs}));
   if name=='v7worker': worker=i
  assert patch('users/'+worker+'/assignments',{'group_ids':[group],'profile_id':profile}).status_code==200
  assert patch('users/'+worker+'/assignments',{'group_ids':['bad'],'profile_id':profile}).status_code==404
  r=post('workstations',{'name':'V07 Tablet','group_id':group,'profile_id':profile}); device=created(r); code=r.json()['code']; assert code not in get('organization').text
  assert 'password' not in get('users').text and not any(x['username'].startswith('device-') for x in get('users').json())
  login('v7editor'); content={'title':'V07 Anleitung','category':'Montage','steps':[{'title':'Teil holen','simple':'Hole das Teil.','text':'Teil bereitstellen.'}]}
  assert post('instructions',{'code':'V7-A',**content}).status_code==403 # multi-group ambiguity
  assert post('instructions',{'code':'V7-A',**content,'group_id':LEGACY}).status_code==403
  assert post('instructions',{'code':'V7-A',**content,'group_id':group,'documentation':'view','steps':[dict(content['steps'][0],kind='safety')]}).status_code==422
  b=io.BytesIO();Image.new('RGB',(16,16),'green').save(b,'PNG'); r=c.post('/api/v1/media',params={'title':'V07 Bild','group_id':group},headers={'Content-Type':'image/png'},content=b.getvalue()); a=created(r)
  content['steps'][0]['media']=[{'asset_id':a,'description':'Grünes Bild'}]
  assert post('instructions',{'code':'V7-X',**content,'group_id':other}).status_code==422
  r=post('instructions',{'code':'V7-A',**content,'group_id':group}); v=created(r); i=r.json()['instruction_id'];assert post(f'versions/{v}/submit',{'revision':1}).status_code==200
  login('v7outsider'); assert not get('versions').json(); assert get('media').json()==[]; assert get(f'media/{a}/file').status_code==404; assert post(f'versions/{v}/new-revision').status_code==404; assert patch(f'versions/{v}',{**content,'revision':2}).status_code==404
  login('v7review'); assert post(f'versions/{v}/approve',{'revision':2}).status_code==200; assert post(f'versions/{v}/publish',{'revision':3}).status_code==200
  login('v7other'); assert get('published').json()==[]; assert get(f'published/{i}').status_code==404; assert get(f'media/{a}/file?version={v}').status_code==404
  u=login('v7worker'); assert u['profile']['size']=='xl' and u['profile']['speech']==False; assert len(get('published').json())==1; assert get(f'media/{a}/file?version={v}').status_code==200
  assert post('sites',{'name':'verboten'}).status_code==403
  r=tablet.post('/api/v1/enroll',json={'code':code}); assert r.status_code==200,r.text;assert r.json()['device'] and r.json()['profile']['mode']=='checklist'; assert tablet.get('/api/v1/published/'+i).status_code==200; assert tablet.get('/api/v1/organization').status_code==403; assert c.post('/api/v1/enroll',json={'code':code}).status_code==401
  login('admin'); assert patch(f'workstations/{device}/assignments',{'name':'V07 Tablet','group_id':other,'profile_id':profile}).status_code==200; assert tablet.get('/api/v1/published/'+i).status_code==404; assert tablet.get(f'/api/v1/media/{a}/file?version={v}').status_code==404
  assert patch(f'workstations/{device}/status',{'active':False}).status_code==200; assert tablet.get('/api/v1/me').status_code==401
  assert post(f'workstations/{device}/code').status_code==409;assert patch(f'workstations/{device}/status',{'active':True}).status_code==200
  code2=post(f'workstations/{device}/code').json()['code'];
  with engine.begin() as db: db.execute(update(devices).where(devices.c.id==device).values(code_expires=0))
  assert tablet.post('/api/v1/enroll',json={'code':code2}).status_code==401
  code3=post(f'workstations/{device}/code').json()['code'];assert tablet.post('/api/v1/enroll',json={'code':code3}).status_code==200
  assert post(f'workstations/{device}/code').status_code==200;assert tablet.get('/api/v1/me').status_code==401
  assert patch(f'users/{worker}/assignments',{'group_ids':[],'profile_id':None}).status_code==200
  login('v7worker'); assert get('published').json()==[]
