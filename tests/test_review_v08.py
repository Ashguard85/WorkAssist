"""Additional V0.8 acceptance/regression cases. No production source modifications.
Uses tests/conftest.py (isolated SQLite); tests asserting intended behaviour may fail.
"""
import io
import json
import zipfile
from concurrent.futures import ThreadPoolExecutor
from fastapi.testclient import TestClient
from pypdf import PdfReader
from sqlalchemy import update, delete, select
from app.main import app, engine, assets, versions, uid
from test_stabilization import H, P, login, publish, content
from test_exports import BASE, sample


def test_R08_01_label_maximum_title_single_page(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL', BASE)
    with TestClient(app, headers=H) as c:
        d = content(); d['title'] = 'W' * 200; d['code'] = uid() + 'ABCD'
        v, _ = publish(c, d)
        r = c.get(f'/api/v1/versions/{v}/export/pdf?layout=label')
        assert r.status_code == 200, r.text
        n = len(PdfReader(io.BytesIO(r.content)).pages)
        assert n == 1, f'Ein A5-Etikett muss auf eine Seite passen; tatsächlich {n} Seiten.'


def test_R08_02_label_multiline_single_page(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL', BASE)
    with TestClient(app, headers=H) as c:
        d = content(); d['title'] = 'A\n' * 99 + 'B'
        v, _ = publish(c, d)
        r = c.get(f'/api/v1/versions/{v}/export/pdf?layout=label')
        assert r.status_code == 200, r.text
        n = len(PdfReader(io.BytesIO(r.content)).pages)
        assert n == 1, f'Ein A5-Etikett muss auf eine Seite passen; tatsächlich {n} Seiten.'


def test_R08_03_technical_symbol_preserved_in_pdf(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL', BASE)
    with TestClient(app, headers=H) as c:
        d = content(); d['steps'][0]['simple'] = 'Kontrolliere ⌀ 4 mm.'
        v, _ = publish(c, d)
        for layout in ('full', 'visual'):
            r = c.get(f'/api/v1/versions/{v}/export/pdf?layout={layout}')
            assert r.status_code == 200, r.text
            text = ' '.join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)
            assert '⌀ 4 mm' in text, f'{layout}: Durchmesserzeichen fehlt im extrahierten Text: {text[-120:]!r}'


def test_R08_04_invisible_only_fields_cannot_be_released():
    with TestClient(app, headers=H) as c:
        login(c, 'redaktion'); d = content()
        d['title'] = '\u200b\u200b'; d['steps'][0]['simple'] = '\u200b'
        r = c.post('/api/v1/instructions', json=d)
        if r.status_code == 422:
            return
        assert r.status_code == 201, r.text
        v = r.json()['id']
        r = c.post(f'/api/v1/versions/{v}/submit', json={'revision': 1})
        assert r.status_code == 422, f'Unsichtbare Pflichtinhalte wurden zur Prüfung zugelassen: HTTP {r.status_code}.'


def test_R08_05_missing_media_fail_closed():
    # Fault injection: simulate an incomplete restore, not a normal UI delete.
    with TestClient(app, headers=H) as c, TestClient(app, headers=H) as p:
        a, v, i = sample(c)
        with engine.begin() as db:
            db.execute(delete(assets).where(assets.c.id == a))
        login(p, 'arbeit')
        status = p.get(f'/api/v1/published/{i}/status?version={v}')
        item = p.get(f'/api/v1/published/{i}')
        assert status.status_code in (404, 409, 422) or (status.status_code == 200 and status.json().get('status') != 'current'), f'Fehlendes Medium: Status {status.json()}, Detail HTTP {item.status_code}.'
        assert item.status_code in (404, 409, 422)


def test_R08_06_withdrawn_export_only_historical(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL', BASE)
    with TestClient(app, headers=H) as c:
        _, v, i = sample(c); prefix = f'/api/v1/versions/{v}/export/'
        assert c.post(f'/api/v1/versions/{v}/withdraw', json={'revision': 4}).status_code == 200
        for suffix in ('qr', 'pdf?layout=label'):
            assert c.get(prefix+suffix).status_code == 409
        for suffix in ('pdf?layout=full', 'pdf?layout=visual'):
            r = c.get(prefix+suffix); assert r.status_code == 200
            assert all('NICHT ZUR AUSFÜHRUNG' in p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)
        r = c.get(prefix+'zip'); assert r.status_code == 200
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            s = json.loads(z.read('instruction.json'))['instruction']
            assert s['current'] is False and s['state'] == 'withdrawn'


def test_R08_07_duplicate_export_media_deduplicated(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL', BASE)
    with TestClient(app, headers=H) as c:
        a, v, i = sample(c)
        login(c, 'redaktion')
        new = c.post(f'/api/v1/versions/{v}/new-revision').json()['id']
        d = next(x['content'] for x in c.get('/api/v1/versions').json() if x['id'] == new)
        d['steps'].append({**d['steps'][0], 'title':'Zweite Kontrolle'})
        assert c.patch(f'/api/v1/versions/{new}', json={**d,'revision':1}).status_code == 200
        assert c.post(f'/api/v1/versions/{new}/submit',json={'revision':2}).status_code == 200
        login(c,'pruefung')
        assert c.post(f'/api/v1/versions/{new}/approve',json={'revision':3}).status_code == 200
        assert c.post(f'/api/v1/versions/{new}/publish',json={'revision':4}).status_code == 200
        r=c.get(f'/api/v1/versions/{new}/export/zip');assert r.status_code==200
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            m=json.loads(z.read('instruction.json')); assert len(m['assets'])==1
            assert len(m['instruction']['content']['steps'])==2
            assert len([n for n in z.namelist() if n.startswith('media/')])==1


def test_R08_08_parallel_catalog_duplicate():
    with TestClient(app, headers=H) as a, TestClient(app, headers=H) as b:
        u=login(a,'redaktion');login(b,'redaktion')
        d={'group_id':u['groups'][0]['id'],'name':'Parallel '+uid(),'kind':'tool'}
        with ThreadPoolExecutor(2) as pool:
            statuses=list(pool.map(lambda c:c.post('/api/v1/resources',json=d).status_code,[a,b]))
        assert sorted(statuses)==[201,409], statuses


def test_R08_09_mutations_require_csrf_header():
    with TestClient(app, headers=H) as c:
        u=login(c,'redaktion');g=u['groups'][0]['id']
        r=c.post('/api/v1/resources',headers={'X-WorkAssist':'0','Origin':'https://foreign.example'},json={'group_id':g,'name':'Unzulässig '+uid(),'kind':'material'})
        assert r.status_code==403


def test_R08_10_stale_draft_write_rejected():
    with TestClient(app, headers=H) as c:
        login(c,'redaktion'); d=content();r=c.post('/api/v1/instructions',json=d);assert r.status_code==201
        v=r.json()['id']; first={**d,'title':'Erste Änderung','revision':1}; second={**d,'title':'Veraltete Änderung','revision':1}
        assert c.patch(f'/api/v1/versions/{v}',json=first).status_code==200
        assert c.patch(f'/api/v1/versions/{v}',json=second).status_code==409
        assert next(x['content']['title'] for x in c.get('/api/v1/versions').json() if x['id']==v)=='Erste Änderung'


def test_R08_11_export_slot_limit(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL', BASE)
    from app.export_routes import slots
    with TestClient(app, headers=H) as c:
        v,_=publish(c)
        assert slots.acquire(False); assert slots.acquire(False)
        try:
            for suffix in ('pdf','zip'):
                assert c.get(f'/api/v1/versions/{v}/export/{suffix}').status_code==429
        finally:
            slots.release();slots.release()
        assert c.get(f'/api/v1/versions/{v}/export/pdf').status_code==200


def test_R08_12_unauthorized_session_after_deactivation(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL', BASE)
    with TestClient(app, headers=H) as c, TestClient(app, headers=H) as admin, TestClient(app, headers=H) as other:
        v,_=publish(c);login(admin,'admin');u=login(other,'redaktion');g=u['groups'][0]['id']
        name='review-'+uid();r=admin.post('/api/v1/users',json={'username':name,'password':P,'role':'editor','group_ids':[g]});assert r.status_code==201
        i=r.json()['id'];login(other,name)
        assert other.get(f'/api/v1/versions/{v}/export/qr').status_code==200
        assert admin.patch(f'/api/v1/users/{i}',json={'active':False}).status_code==200
        for fmt in ('qr','pdf','zip'):
            assert other.get(f'/api/v1/versions/{v}/export/{fmt}').status_code==401
        assert other.get('/api/v1/resources').status_code==401
