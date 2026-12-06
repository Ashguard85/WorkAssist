import os, tempfile
from pathlib import Path
from fastapi.testclient import TestClient
from app.main import app
H={'X-WorkAssist':'1'}
P='Test-Only-12345'
def test_workflow():
 with TestClient(app,headers=H) as c:
  def login(name):
   assert c.post('/api/v1/login',json={'username':name,'password':P}).status_code==200
  def logout(): assert c.post('/api/v1/logout').status_code==200
  def post(p,d=None): return c.post('/api/v1/'+p,json=d)
  def get(p): return c.get('/api/v1/'+p)
  assert get('published').status_code==401
  assert c.post('/api/v1/login',headers={'X-WorkAssist':'0'},json={'username':'admin','password':P}).status_code==403
  login('redaktion')
  d={'code':'TEST-1','title':'Test','category':'Montage','materials':['A'],'steps':[{'title':'Testschritt','simple':'Mach das.','text':'Test','kind':'instruction','art':'none'}]}
  r=post('instructions',d); assert r.status_code==201,r.text; v=r.json()['id']; i=r.json()['instruction_id']; content={k:x for k,x in d.items() if k!='code'}
  assert post(f'versions/{v}/approve',{'revision':1}).status_code==403
  assert c.patch(f'/api/v1/versions/{v}',json={**content,'revision':1}).status_code==200
  assert c.patch(f'/api/v1/versions/{v}',json={**content,'revision':1}).status_code==409
  assert post(f'versions/{v}/submit',{'revision':2}).status_code==200
  assert c.patch(f'/api/v1/versions/{v}',json={**content,'revision':3}).status_code==403
  logout();login('arbeit'); assert get('published/'+i).status_code==404; assert get('versions').status_code==403; assert post('instructions',d).status_code==403; logout()
  login('pruefung'); assert post(f'versions/{v}/approve',{'revision':3}).status_code==200; assert post(f'versions/{v}/publish',{'revision':4}).status_code==200; logout()
  login('arbeit'); assert get('published/'+i).json()['content']['title']=='Test'; logout()
  login('redaktion');r=post(f'versions/{v}/new-revision'); assert r.status_code==200,r.text; new=r.json()['id']; assert post(f'versions/{v}/new-revision').status_code==409; assert c.patch(f'/api/v1/versions/{new}',json={**content,'title':'Neu','revision':1}).status_code==200; assert get('published/'+i).json()['content']['title']=='Test'; assert post(f'versions/{new}/submit',{'revision':2}).status_code==200; logout()
  login('pruefung'); assert post(f'versions/{new}/approve',{'revision':3}).status_code==200; assert post(f'versions/{new}/publish',{'revision':4}).status_code==200; assert get('published/'+i).json()['content']['title']=='Neu'; assert post(f'versions/{new}/withdraw',{'revision':5}).status_code==200; logout()
  login('arbeit'); assert get('published/'+i).status_code==404; logout()
  login('admin'); assert get('audit').status_code==200; assert get('versions').status_code==403; assert post('users',{'username':'new','password':P,'role':'player'}).status_code==201; user=next(x for x in get('users').json() if x['username']=='new'); assert c.patch('/api/v1/users/'+user['id'],json={'active':False}).status_code==200; logout(); assert post('login',{'username':'new','password':P}).status_code==401
