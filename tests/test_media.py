import io, os, tempfile, subprocess
from PIL import Image
from pathlib import Path
# test_core configures the temporary DB before app import when running together.
os.environ.setdefault('DATABASE_URL','sqlite:///'+str(Path(tempfile.mkdtemp())/'media.db'))
os.environ.setdefault('BOOTSTRAP_PASSWORD','Test-Only-12345')
os.environ.setdefault('DEMO_DATA','1')
from app.main import app
from fastapi.testclient import TestClient
H={'X-WorkAssist':'1'}
P=os.environ['BOOTSTRAP_PASSWORD']
def test_media_lifecycle():
 with TestClient(app,headers=H) as c:
  def login(name):
   c.post('/api/v1/logout'); assert c.post('/api/v1/login',json={'username':name,'password':P}).status_code==200
  def upload(data,mime,title='Werkstück'): return c.post('/api/v1/media',params={'title':title},headers={'Content-Type':mime},content=data)
  def get(path): return c.get('/api/v1/'+path)
  def post(path,body=None): return c.post('/api/v1/'+path,json=body)
  b=io.BytesIO();Image.new('RGB',(320,240),(160,185,95)).save(b,'PNG');data=b.getvalue()
  assert get('media').status_code==401
  login('arbeit');assert upload(data,'image/png').status_code==403
  login('redaktion'); assert upload(b'<svg/>','image/svg+xml').status_code==415;assert upload(b'not an image','image/png').status_code==422
  r=upload(data,'image/png');assert r.status_code==201,r.text;a=r.json();assert a['mime']=='image/jpeg' and a['width']==320
  f=f'media/{a["id"]}/file';assert get(f).status_code==200;assert get('media').status_code==200
  r=c.get('/api/v1/'+f,headers={'Range':'bytes=0-9'});assert r.status_code==206 and len(r.content)==10
  assert c.get('/api/v1/'+f,headers={'Range':'bytes=99999999-'}).status_code==416
  step={'title':'Bild ansehen','simple':'Schau auf das Bild.','text':'Kontrolliere das Werkstück.','media':[{'asset_id':a['id'],'description':'Grünes Werkstück, Pfeil in der Mitte','markers':[{'kind':'arrow','x':50,'y':50}]}]}
  content={'title':'Medientest','category':'Montage','steps':[step]}
  r=post('instructions',{'code':'MEDIA-TEST',**content});assert r.status_code==201,r.text;v=r.json()['id'];i=r.json()['instruction_id']
  assert post(f'versions/{v}/submit',{'revision':1}).status_code==200
  login('arbeit');assert get(f+'?version='+v).status_code==404;assert get('media').status_code==403
  login('pruefung');assert get(f).status_code==200;assert post(f'versions/{v}/approve',{'revision':2}).status_code==200;assert post(f'versions/{v}/publish',{'revision':3}).status_code==200
  login('arbeit');assert get(f).status_code==404;assert get(f+'?version='+v).status_code==200
  original=get('published/'+i).json()['content']['steps'][0]['media'][0];assert original['markers'][0]['x']==50 and original['asset']['width']==320
  login('redaktion');r=post(f'versions/{v}/new-revision');assert r.status_code==200;nv=r.json()['id']
  step['media'][0]['markers'][0]['x']=70
  assert c.patch('/api/v1/versions/'+nv,json={**content,'revision':1}).status_code==200
  assert get('published/'+i).json()['content']['steps'][0]['media'][0]['markers'][0]['x']==50
  assert post(f'versions/{nv}/submit',{'revision':2}).status_code==200
  login('pruefung');assert post(f'versions/{nv}/approve',{'revision':3}).status_code==200;assert post(f'versions/{nv}/publish',{'revision':4}).status_code==200
  login('arbeit');assert get(f+'?version='+v).status_code==404;assert get(f+'?version='+nv).status_code==200;assert get('published/'+i).json()['content']['steps'][0]['media'][0]['markers'][0]['x']==70
  login('pruefung');assert post(f'versions/{nv}/withdraw',{'revision':5}).status_code==200
  login('arbeit');assert get(f+'?version='+nv).status_code==404

def test_audio_validation():
 import wave, shutil
 if not shutil.which('ffprobe'):
  import pytest;pytest.skip('ffprobe fehlt')
 with TestClient(app,headers=H) as c:
  assert c.post('/api/v1/login',json={'username':'redaktion','password':P}).status_code==200
  b=io.BytesIO()
  with wave.open(b,'wb') as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(8000);w.writeframes(b'\0\0'*800)
  r=c.post('/api/v1/media?title=Audio',headers={'Content-Type':'audio/wav'},content=b.getvalue());assert r.status_code==201,r.text;assert r.json()['kind']=='audio'
  assert c.post('/api/v1/media?title=Fehler',headers={'Content-Type':'video/mp4'},content=b'not video').status_code==422

def test_video_validation():
 import shutil, pytest
 if not shutil.which('ffmpeg') or not shutil.which('ffprobe'): pytest.skip('ffmpeg fehlt')
 with tempfile.TemporaryDirectory() as d:
  path=Path(d)/'video.mp4'
  subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','color=c=green:s=160x120:r=10:d=0.5','-c:v','libx264','-pix_fmt','yuv420p',str(path)],check=True,timeout=20)
  with TestClient(app,headers=H) as c:
   assert c.post('/api/v1/login',json={'username':'redaktion','password':P}).status_code==200
   r=c.post('/api/v1/media?title=Video',headers={'Content-Type':'video/mp4'},content=path.read_bytes());assert r.status_code==201,r.text;assert r.json()['kind']=='video'
   assert c.post('/api/v1/media?title=Falsch',headers={'Content-Type':'audio/mp4'},content=path.read_bytes()).status_code==422
