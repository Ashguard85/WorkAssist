"""Regression cases from the V0.7 review. Uses the existing isolated test database."""
import json
import time
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from sqlalchemy import insert, update, select
from app.main import app, engine, versions, instructions, auth_attempts, sessions, uid, now
from app.security import reserve_attempt
from fastapi import HTTPException

H={'X-WorkAssist':'1'}
P='Test-Only-12345'

def login(c,name):
    r=c.post('/api/v1/login',json={'username':name,'password':P})
    assert r.status_code==200,r.text
    return r.json()

def content():
    return {'code':'REG-'+uid()[:8],'title':'Material vorbereiten','category':'Montage','steps':[{'title':'Teil bereitstellen','simple':'Hole das Teil.','text':'Lege das Teil auf den Tisch.'}]}

def publish(c, d=None):
    login(c,'redaktion')
    r=c.post('/api/v1/instructions',json=d or content()); assert r.status_code==201,r.text
    v,i=r.json()['id'],r.json()['instruction_id']
    assert c.post(f'/api/v1/versions/{v}/submit',json={'revision':1}).status_code==200
    login(c,'pruefung')
    assert c.post(f'/api/v1/versions/{v}/approve',json={'revision':2}).status_code==200
    assert c.post(f'/api/v1/versions/{v}/publish',json={'revision':3}).status_code==200
    return v,i

def test_withdraw_correct_republish():
    with TestClient(app,headers=H) as c,TestClient(app,headers=H) as player:
        v,i=publish(c); login(player,'arbeit')
        url=f'/api/v1/published/{i}/status?version={v}'
        assert player.get(url).json()=={'status':'current'}
        assert c.post(f'/api/v1/versions/{v}/withdraw',json={'revision':4}).status_code==200
        assert player.get(url).json()=={'status':'withdrawn'}
        assert player.get(f'/api/v1/published/{i}').status_code==404
        login(c,'redaktion')
        r=c.post(f'/api/v1/versions/{v}/new-revision'); assert r.status_code==200,r.text
        new=r.json()['id']
        assert c.post(f'/api/v1/versions/{v}/new-revision').status_code==409
        assert player.get(f'/api/v1/published/{i}/status?version={new}').status_code==404
        assert c.post(f'/api/v1/versions/{new}/submit',json={'revision':1}).status_code==200
        login(c,'pruefung')
        assert c.post(f'/api/v1/versions/{new}/approve',json={'revision':2}).status_code==200
        assert c.post(f'/api/v1/versions/{new}/publish',json={'revision':3}).status_code==200
        assert player.get(url).json()=={'status':'withdrawn'}
        assert player.get(f'/api/v1/published/{i}').json()['id']==new

def test_blank_and_placeholder_validation():
    with TestClient(app,headers=H) as c:
        login(c,'redaktion')
        for field in ['code','title','category']:
            d=content(); d[field]=' \t '; assert c.post('/api/v1/instructions',json=d).status_code==422
        for field in ['title','simple']:
            d=content(); d['steps'][0][field]=' \n '; assert c.post('/api/v1/instructions',json=d).status_code==422
        d=content(); d['materials']=[' '];assert c.post('/api/v1/instructions',json=d).status_code==422
        d=content(); d['steps'][0]['simple']='Beschreibe die Tätigkeit.'
        r=c.post('/api/v1/instructions',json=d);assert r.status_code==201
        v=r.json()['id']; assert c.post(f'/api/v1/versions/{v}/submit',json={'revision':1}).status_code==422
        d=content();r=c.post('/api/v1/instructions',json=d); v=r.json()['id']
        d['title']=' ';assert c.patch(f'/api/v1/versions/{v}',json={**d,'revision':1}).status_code==422
        # Simulate pre-existing invalid content from V0.7 already submitted for review.
        assert c.post(f'/api/v1/versions/{v}/submit',json={'revision':1}).status_code==200
        with engine.begin() as db: db.execute(update(versions).where(versions.c.id==v).values(content=json.dumps(d)))
        login(c,'pruefung');assert c.post(f'/api/v1/versions/{v}/approve',json={'revision':2}).status_code==422
        assert c.post(f'/api/v1/versions/{v}/return',json={'revision':2}).status_code==200

def test_normal_update_and_concurrent_revision():
    with TestClient(app,headers=H) as c,TestClient(app,headers=H) as p,TestClient(app,headers=H) as c2:
        v,i=publish(c);login(p,'arbeit');login(c,'redaktion');login(c2,'redaktion')
        with ThreadPoolExecutor(2) as pool:
            result=list(pool.map(lambda cl:cl.post(f'/api/v1/versions/{v}/new-revision'),[c,c2]))
        assert sorted(r.status_code for r in result)==[200,409]
        new=next(r.json()['id'] for r in result if r.status_code==200)
        assert c.post(f'/api/v1/versions/{new}/submit',json={'revision':1}).status_code==200
        login(c,'pruefung');assert c.post(f'/api/v1/versions/{new}/approve',json={'revision':2}).status_code==200
        assert c.post(f'/api/v1/versions/{new}/publish',json={'revision':3}).status_code==200
        assert p.get(f'/api/v1/published/{i}/status?version={v}').json()=={'status':'updated'}
        assert p.get(f'/api/v1/published/{i}/status?version={uid()}').status_code==404
        assert c.post(f'/api/v1/versions/{v}/withdraw',json={'revision':5}).status_code==403

def test_throttle_and_cleanup():
    with TestClient(app,headers=H) as c:
        name='absent-'+uid()
        for _ in range(10): assert c.post('/api/v1/login',json={'username':name,'password':'wrong'}).status_code==401
        r=c.post('/api/v1/login',json={'username':name.upper(),'password':'wrong'})
        assert r.status_code==429 and int(r.headers['Retry-After'])>0
        # An unrelated user can still sign in; expired sessions are removed.
        expired=uid()
        with engine.begin() as db: db.execute(insert(sessions).values(token=expired,uid='expired',expires=0))
        login(c,'arbeit')
        with engine.connect() as db: assert db.execute(select(sessions).where(sessions.c.token==expired)).first() is None
        # Counter is atomic under concurrent attempts.
        key=uid()
        def attempt(_):
            try: reserve_attempt(engine,auth_attempts,'test',key,3);return 200
            except HTTPException as e:return e.status_code
        with ThreadPoolExecutor(8) as pool: result=list(pool.map(attempt,range(8)))
        assert result.count(200)==3 and result.count(429)==5
        # Simulate expiry of the quota, no sleeps or wall-clock waiting.
        with engine.begin() as db: db.execute(update(auth_attempts).values(window=0))
        assert c.post('/api/v1/login',json={'username':name,'password':'wrong'}).status_code==401

def test_invalid_legacy_publication_hidden():
    with TestClient(app,headers=H) as c,TestClient(app,headers=H) as p:
        v,i=publish(c);login(p,'arbeit')
        d=content();d['title']='   '
        with engine.begin() as db: db.execute(update(versions).where(versions.c.id==v).values(content=json.dumps(d)))
        assert p.get(f'/api/v1/published/{i}').status_code==404
        assert p.get(f'/api/v1/published/{i}/status?version={v}').json()=={'status':'invalid'}
        assert all(x['instruction_id']!=i for x in p.get('/api/v1/published').json())
        assert c.post(f'/api/v1/versions/{v}/withdraw',json={'revision':4}).status_code==200

def test_session_rotation_and_protected_status():
    with TestClient(app,headers=H) as c,TestClient(app,headers=H) as stale:
        v,i=publish(c)
        login(c,'arbeit');token=c.cookies.get('wa_session');assert token
        stale.cookies.set('wa_session',token)
        assert stale.get(f'/api/v1/published/{i}/status?version={v}').status_code==200
        login(c,'redaktion')
        assert stale.get(f'/api/v1/published/{i}/status?version={v}').status_code==401
        login(c,'admin')
        assert c.get(f'/api/v1/published/{i}/status?version={v}').status_code==404
        r=c.get('/api/v1/me');assert r.headers['Cache-Control']=='no-store'

def test_media_range_exact_and_invalid():
    import io
    from PIL import Image
    with TestClient(app,headers=H) as c:
        login(c,'redaktion');b=io.BytesIO();Image.new('RGB',(16,16),'green').save(b,'PNG')
        r=c.post('/api/v1/media?title=Range%20test',headers={'Content-Type':'image/png'},content=b.getvalue());assert r.status_code==201,r.text
        url=f'/api/v1/media/{r.json()["id"]}/file';data=c.get(url).content
        for header,expected in [('bytes=0-9',data[:10]),('bytes=-12',data[-12:]),('bytes=10-',data[10:])]:
            r=c.get(url,headers={'Range':header});assert r.status_code==206 and r.content==expected
        for header in ['bytes=-0','bytes=10-2','bytes=0-2,5-7','bytes='+('9'*100)+'-']:
            assert c.get(url,headers={'Range':header}).status_code==416
