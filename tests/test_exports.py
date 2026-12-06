import hashlib, io, json, zipfile
from pathlib import Path
from PIL import Image
from fastapi.testclient import TestClient
from pypdf import PdfReader
from app.main import app, uid
from app.export_documents import document_pdf, qr_png
from app.export_routes import public_url
from test_stabilization import login, publish, content, H

BASE='https://workassist.example.test'

def make_media(c):
    login(c,'redaktion')
    b=io.BytesIO(); Image.new('RGB',(480,320),'#b7c7aa').save(b,'PNG')
    r=c.post('/api/v1/media?title=Prüfteil',headers={'Content-Type':'image/png'},content=b.getvalue()); assert r.status_code==201,r.text
    return r.json()['id']

def sample(c):
    a=make_media(c); d=content(); d['title']='Schrauben verpacken – Test'; d['materials']=['4 Schrauben M4','1 Schachtel'];d['steps'][0].update(title='Schrauben kontrollieren',simple='Zähle 4 Schrauben.',text='**Prüfe** <4> Schrauben & Schachtel.',kind='check',media=[{'asset_id':a,'description':'Werkstück mit markiertem Bereich','markers':[{'kind':'circle','x':50,'y':50},{'kind':'number','number':1,'x':70,'y':70}]}]); v,i=publish(c,d); return a,v,i

def test_export_formats_and_archive_revision(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL',BASE)
    with TestClient(app,headers=H) as c:
        a,v,i=sample(c); prefix=f'/api/v1/versions/{v}/export/'
        r=c.get(prefix+'qr',headers={'Host':'attacker.invalid'});assert r.status_code==200,r.text; qr=r.content; assert qr.startswith(b'\x89PNG'); assert r.headers['cache-control']=='no-store'; assert public_url(i)==BASE+'/#anleitung='+i
        r=c.get(prefix+'pdf?language=normal'); assert r.status_code==200,r.text; pdf=PdfReader(io.BytesIO(r.content)); text=' '.join(p.extract_text() for p in pdf.pages); assert 'Schrauben kontrollieren' in text and 'Prüfe <4> Schrauben & Schachtel.' in text and 'Revision 1' in text
        r=c.get(prefix+'pdf?layout=visual'); assert r.status_code==200,r.text; pdf=PdfReader(io.BytesIO(r.content)); assert len(pdf.pages)>=2 and 'Zähle 4 Schrauben.' in ' '.join(p.extract_text() for p in pdf.pages)
        r=c.get(prefix+'pdf?layout=label'); assert r.status_code==200,r.text; assert len(PdfReader(io.BytesIO(r.content)).pages)==1
        r=c.get(prefix+'zip'); assert r.status_code==200,r.text
        with zipfile.ZipFile(io.BytesIO(r.content)) as z:
            manifest=json.loads(z.read('instruction.json')); assert manifest['instruction']['id']==v and manifest['current_url']==BASE+'/#anleitung='+i
            assert manifest['instruction']['content']['steps'][0]['media'][0]['markers'][1]['number']==1
            assert 'author' not in manifest['instruction'] and 'reviewer' not in manifest['instruction']
            asset=manifest['assets'][0]; assert hashlib.sha256(z.read(asset['path'])).hexdigest()==asset['sha256']; assert asset['id']==a
            assert z.testzip() is None
        login(c,'redaktion'); new=c.post(f'/api/v1/versions/{v}/new-revision').json()['id']; assert c.get(f'/api/v1/versions/{new}/export/pdf').status_code==409
        assert c.post(f'/api/v1/versions/{new}/submit',json={'revision':1}).status_code==200
        login(c,'pruefung'); assert c.post(f'/api/v1/versions/{new}/approve',json={'revision':2}).status_code==200; assert c.post(f'/api/v1/versions/{new}/publish',json={'revision':3}).status_code==200
        assert c.get(f'/api/v1/versions/{new}/export/qr').content==qr
        r=c.get(prefix+'pdf');assert r.status_code==200;assert 'NICHT ZUR AUSFÜHRUNG' in ' '.join(p.extract_text() for p in PdfReader(io.BytesIO(r.content)).pages)
        assert c.get(prefix+'qr').status_code==409 and c.get(prefix+'pdf?layout=label').status_code==409
        assert c.post(f'/api/v1/versions/{new}/withdraw',json={'revision':4}).status_code==200
        login(c,'arbeit');assert c.get('/api/v1/published/'+i).status_code==404

def test_export_access_config_and_limits(monkeypatch):
    monkeypatch.setenv('PUBLIC_BASE_URL',BASE)
    with TestClient(app,headers=H) as c, TestClient(app,headers=H) as other:
        _,v,i=sample(c);prefix=f'/api/v1/versions/{v}/export/'
        for fmt in ('pdf','qr','zip'): assert other.get(prefix+fmt).status_code==401
        login(other,'arbeit')
        for fmt in ('pdf','qr','zip'): assert other.get(prefix+fmt).status_code==403
        login(other,'admin');
        for fmt in ('pdf','qr','zip'): assert other.get(prefix+fmt).status_code==403
        s=other.post('/api/v1/sites',json={'name':'Export '+uid()}).json()['id'];g=other.post('/api/v1/groups',json={'site_id':s,'department':'Test','name':'Fremd'}).json()['id']
        name='other-'+uid();assert other.post('/api/v1/users',json={'username':name,'password':'Test-Only-12345','role':'editor','group_ids':[g]}).status_code==201;login(other,name)
        for fmt in ('pdf','qr','zip'): assert other.get(prefix+fmt).status_code==404
        for invalid in ('','javascript:alert(1)','https://user:pw@example.test','https://example.test/path','https://example.test/?x=1'):
            monkeypatch.setenv('PUBLIC_BASE_URL',invalid);assert c.get(prefix+'qr').status_code==503
        monkeypatch.setenv('PUBLIC_BASE_URL',BASE)
        import app.export_routes as routes
        monkeypatch.setattr(routes,'MAX_ARCHIVE',1);assert c.get(prefix+'zip').status_code==413
        monkeypatch.setattr(routes,'MAX_PDF_IMAGES',0);assert c.get(prefix+'pdf').status_code==413
        assert c.get(prefix+'pdf?layout=label').status_code==200
        assert c.get(prefix+'pdf?layout=bogus').status_code==422

def test_long_text_and_markup_pdf():
    # No remote content or raw markup is interpreted by ReportLab.
    d={'id':uid(),'instruction_id':uid(),'code':'AA-1','number':3,'state':'published','current':True,'updated':'2026-12-05T10:00:00Z','content':{'title':'ÄÖÜ & <b> '+('A'*180),'category':'Montage','materials':['x'*500],'steps':[{'title':'Sicherheit','simple':'Text '*100,'text':'<img src="https://invalid.invalid/x"/> **fett** '+('B'*3900),'kind':'safety','art':'none','media':[]}]}}
    for layout in ('full','visual','label'):
        data=document_pdf(d,BASE+'/#anleitung='+d['instruction_id'],lambda _:None,'normal',layout)
        reader=PdfReader(io.BytesIO(data)); assert len(reader.pages)>=1
        if layout=='label': assert len(reader.pages)==1
