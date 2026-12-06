from fastapi.testclient import TestClient
from app.main import app,uid
from test_stabilization import login, publish, content,H

def test_catalog_snapshot_permissions():
    with TestClient(app,headers=H) as c,TestClient(app,headers=H) as other:
        u=login(c,'redaktion');g=u['groups'][0]['id'];name='Schraube '+uid()
        d={'kind':'material','name':name,'unit':'Stück','reference':'M4','active':True,'group_id':g}
        assert c.post('/api/v1/resources',json={**d,'name':' '}).status_code==422
        r=c.post('/api/v1/resources',json=d);assert r.status_code==201,r.text;i=r.json()['id']
        assert c.post('/api/v1/resources',json=d).status_code==409
        assert any(x['id']==i for x in c.get('/api/v1/resources').json())
        guide=content();guide['materials']=['4 Stück '+name+' (M4)'];v,inst=publish(c,guide)
        assert c.patch('/api/v1/resources/'+i,json={**d,'name':'Neu'}).status_code==403
        login(c,'redaktion');assert c.patch('/api/v1/resources/'+i,json={**d,'name':'Neu','active':False}).status_code==200
        assert c.get('/api/v1/published/'+inst).json()['content']['materials']==guide['materials']
        login(other,'arbeit');assert other.get('/api/v1/resources').status_code==403
        login(other,'admin');s=other.post('/api/v1/sites',json={'name':'Resource '+uid()}).json()['id'];g2=other.post('/api/v1/groups',json={'site_id':s,'department':'Test','name':'Fremd'}).json()['id'];n='resource-'+uid();assert other.post('/api/v1/users',json={'username':n,'password':'Test-Only-12345','role':'editor','group_ids':[g2]}).status_code==201;login(other,n)
        assert all(x['id']!=i for x in other.get('/api/v1/resources').json());assert other.patch('/api/v1/resources/'+i,json=d).status_code==404;assert other.post('/api/v1/resources',json=d).status_code==403
