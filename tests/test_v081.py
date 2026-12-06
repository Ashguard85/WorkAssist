"""Extra regression tests for V0.8.1. Fault injection only into temporary SQLite."""
import io
import json
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select, update, delete
from pypdf import PdfReader
from app.main import app, engine, assets, media_scopes, versions, instructions, uid
from test_stabilization import H, login, publish, content
from test_exports import sample, BASE

@pytest.mark.parametrize('fault',['missing','truncated','scope'])
def test_media_fault_blocks_all_player_paths_and_exports(monkeypatch,fault):
    monkeypatch.setenv('PUBLIC_BASE_URL',BASE)
    with TestClient(app,headers=H) as c, TestClient(app,headers=H) as p:
        a,v,i=sample(c);login(p,'arbeit')
        assert p.get(f'/api/v1/published/{i}/status?version={v}').json()=={'status':'current'}
        with engine.begin() as db:
            if fault=='missing': db.execute(delete(assets).where(assets.c.id==a))
            elif fault=='truncated': db.execute(update(assets).where(assets.c.id==a).values(data=b'x'))
            else: db.execute(update(media_scopes).where(media_scopes.c.asset_id==a).values(group_id=uid()))
        assert p.get(f'/api/v1/published/{i}/status?version={v}').json()=={'status':'invalid'}
        assert p.get(f'/api/v1/published/{i}').status_code==404
        assert all(x['instruction_id']!=i for x in p.get('/api/v1/published').json())
        assert p.get(f'/api/v1/media/{a}/file?version={v}').status_code==404
        for fmt in ('pdf','qr','zip'):
            assert c.get(f'/api/v1/versions/{v}/export/{fmt}').status_code==422
        assert c.post(f'/api/v1/versions/{v}/withdraw',json={'revision':4}).status_code==200

@pytest.mark.parametrize('invisible',['\u200b','\u200d','\u2060','\ufeff','\u0301','\u2800','\u3164','\u115f','\u034f','\u00ad'])
def test_invisible_values_rejected(invisible):
    with TestClient(app,headers=H) as c:
        login(c,'redaktion')
        d=content();d['title']=invisible
        assert c.post('/api/v1/instructions',json=d).status_code==422
        d=content();d['steps'][0]['simple']=invisible
        assert c.post('/api/v1/instructions',json=d).status_code==422


def test_legacy_invisible_publication_and_unicode_normalization():
    with TestClient(app,headers=H) as c,TestClient(app,headers=H) as p:
        d=content();d['title']='Pru\u0308fe ⌀ 4 mm';v,i=publish(c,d);login(p,'arbeit')
        assert p.get(f'/api/v1/published/{i}').json()['content']['title']=='Prüfe ⌀ 4 mm'
        d['steps'][0]['simple']='\u200b\u2060'
        with engine.begin() as db: db.execute(update(versions).where(versions.c.id==v).values(content=json.dumps(d)))
        assert p.get(f'/api/v1/published/{i}/status?version={v}').json()=={'status':'invalid'}
        assert p.get(f'/api/v1/published/{i}').status_code==404


def test_pdf_technical_symbols_and_bold(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL',BASE)
    symbols='⌀ Ø ± × µ ° ≤ ≥ √ Ω ² ³ →'
    with TestClient(app,headers=H) as c:
        d=content();d['title']='Prüfung '+symbols;d['steps'][0]['simple']=symbols;d['steps'][0]['text']='**'+symbols+'**';v,_=publish(c,d)
        for layout,language in [('full','normal'),('full','simple'),('visual','simple'),('label','simple')]:
            r=c.get(f'/api/v1/versions/{v}/export/pdf?layout={layout}&language={language}')
            assert r.status_code==200,r.text
            pdf=PdfReader(io.BytesIO(r.content));text=' '.join(p.extract_text() for p in pdf.pages)
            assert symbols in text,repr(text)
            if layout=='label': assert len(pdf.pages)==1


def test_unsupported_pdf_character_is_explicit_error(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL',BASE)
    with TestClient(app,headers=H) as c:
        d=content();d['steps'][0]['simple']='Teil prüfen 🦄';v,_=publish(c,d)
        r=c.get(f'/api/v1/versions/{v}/export/pdf?layout=visual');assert r.status_code==422
        assert 'U+1F984' in r.json()['detail']
        # QR and machine-readable ZIP are unaffected by PDF font coverage.
        assert c.get(f'/api/v1/versions/{v}/export/qr').status_code==200
        assert c.get(f'/api/v1/versions/{v}/export/zip').status_code==200


def test_label_maximum_title_with_image_and_long_code(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL',BASE)
    with TestClient(app,headers=H) as c:
        a,_,_=sample(c);d=content();d['code']=uid()+'LONG';d['title']='W'*200
        d['steps'][0]['media']=[{'asset_id':a,'description':'Bild'}];v,_=publish(c,d)
        r=c.get(f'/api/v1/versions/{v}/export/pdf?layout=label');assert r.status_code==200,r.text
        pdf=PdfReader(io.BytesIO(r.content));assert len(pdf.pages)==1
        page=pdf.pages[0];assert 594<float(page.mediabox.width)<596;assert 419<float(page.mediabox.height)<421
        assert d['code'] in page.extract_text();assert 'QR-Code' in page.extract_text()
        assert 'W'*200 in ''.join(page.extract_text().split()) or '(gekürzt)' in page.extract_text()
