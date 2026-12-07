import os, secrets, hashlib, hmac, time, uuid, json, io, re, subprocess, tempfile, unicodedata
from typing import Literal
from PIL import Image, ImageOps, UnidentifiedImageError
from datetime import datetime, timezone
from pathlib import Path
from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, ValidationError
from contextlib import contextmanager
from app.security import reserve_attempt, clear_attempt
from sqlalchemy import select, insert, update, func, text
from sqlalchemy.exc import IntegrityError

BASE=Path(__file__).parent
from app.db import (engine, md, auth_attempts, users, sessions, instructions, versions, audit, assets, sites, groups, members, scopes, media_scopes, profiles, profile_links, devices, media_integrity, hash_expression)
from app.migration import migrate
LEGACY='00000000-0000-4000-8000-000000000001'
LEGACY_SITE='00000000-0000-4000-8000-000000000002'
roles={'player','editor','reviewer','admin'}
uid=lambda: str(uuid.uuid4())
now=lambda: datetime.now(timezone.utc).isoformat()
def pw_hash(p):
 s=secrets.token_hex(16); return s+':'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),600000).hex()
def verify(p,h):
 s,d=h.split(':'); return hmac.compare_digest(d,hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(s),600000).hex())
DUMMY_HASH='00'*16+':'+'00'*32
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
def event(c,u,a,t): c.execute(insert(audit).values(id=uid(),actor=u,action=a,target=t,at=now()))
def row(c,table,cond): return c.execute(select(table).where(cond)).mappings().first()
def must(r):
 if r is None: raise HTTPException(404,'Nicht gefunden.')
 return r

def initialize_base():
 migrate(engine)
 with lifecycle_write() as c:
  if c.dialect.name=='postgresql': c.execute(text('SELECT pg_advisory_xact_lock(72408201)'))
  if c.execute(select(users.c.id).limit(1)).first(): return
  password=os.getenv('BOOTSTRAP_PASSWORD','')
  if len(password)<12: raise RuntimeError('BOOTSTRAP_PASSWORD mit mindestens 12 Zeichen setzen.')
  c.execute(insert(users).values(id=uid(),username='admin',password=pw_hash(password),role='admin',active=True,language='simple'))
  if os.getenv('DEMO_DATA','0')=='1':
   a=uid(); b=uid(); inst=uid(); v=uid()
   for id_,name,role in [(a,'redaktion','editor'),(b,'pruefung','reviewer'),(uid(),'arbeit','player')]: c.execute(insert(users).values(id=id_,username=name,password=pw_hash(password),role=role,active=True,language='simple'))
   content={'title':'Schrauben verpacken','category':'Verpackung','materials':['1 Schachtel','4 Schrauben'],'steps':[{'title':'Schachtel bereitstellen','simple':'Hole eine Schachtel.','text':'Stelle eine leere Schachtel auf den Tisch.','kind':'instruction','art':'box'},{'title':'Vier Schrauben einlegen','simple':'Lege 4 Schrauben hinein.','text':'Zähle vier Schrauben ab und lege sie in die Schachtel.','kind':'instruction','art':'screws'},{'title':'Inhalt kontrollieren','simple':'Sind es genau 4 Schrauben?','text':'Kontrolliere die Anzahl der Schrauben.','kind':'check','art':'screws'},{'title':'Schachtel schliessen','simple':'Mach die Schachtel zu.','text':'Schliesse den Deckel vollständig.','kind':'instruction','art':'closed'}]}
   c.execute(insert(instructions).values(id=inst,code='AA-0001',published=v)); c.execute(insert(versions).values(id=v,instruction_id=inst,number=1,state='published',content=json.dumps(content,ensure_ascii=False),author=a,reviewer=b,updated=now(),revision=1))

def initialize():
 initialize_base()
 with lifecycle_write() as c:
  if c.dialect.name=='postgresql': c.execute(text('SELECT pg_advisory_xact_lock(72408201)'))
  if not row(c,groups,groups.c.id==LEGACY):
   c.execute(insert(sites).values(id=LEGACY_SITE,name='Bestehender Standort'))
   c.execute(insert(groups).values(id=LEGACY,site_id=LEGACY_SITE,department='Allgemein',name='Bestandsgruppe'))
   for x in c.execute(select(users.c.id,users.c.role)).mappings().all():
    if x['role']!='admin': c.execute(insert(members).values(user_id=x['id'],group_id=LEGACY))
   for x in c.execute(select(instructions.c.id)).scalars().all(): c.execute(insert(scopes).values(instruction_id=x,group_id=LEGACY))
   for x in c.execute(select(assets.c.id)).scalars().all(): c.execute(insert(media_scopes).values(asset_id=x,group_id=LEGACY))

def group_ids(c,u):
 return set(c.execute(select(members.c.group_id).where(members.c.user_id==u['id'])).scalars())
def choose_group(c,u,g=None):
 allowed=group_ids(c,u)
 if g is None and len(allowed)==1: g=next(iter(allowed))
 if g not in allowed: raise HTTPException(403,'Bitte eine berechtigte Arbeitsgruppe auswählen.')
 return g
def instruction_group(c,i):
 return c.execute(select(scopes.c.group_id).where(scopes.c.instruction_id==i)).scalar_one_or_none()
def accessible(c,u,i):
 return instruction_group(c,i) in group_ids(c,u)
def check_scope(c,u,i):
 if not accessible(c,u,i): raise HTTPException(404,'Nicht gefunden.')
def check_media_scope(c,d,g):
 ids={m['asset_id'] for st in d['steps'] for m in st.get('media',[])}
 if not ids: return
 allowed=set(c.execute(select(media_scopes.c.asset_id).where(media_scopes.c.asset_id.in_(ids),media_scopes.c.group_id==g)).scalars()) if g is not None else set()
 if allowed!=ids: raise HTTPException(422,'Medium gehört nicht zur Arbeitsgruppe.')
def group_list(c,u=None):
 q=select(groups,sites.c.name.label('site_name')).join(sites,groups.c.site_id==sites.c.id)
 if u is not None: q=q.where(groups.c.id.in_(group_ids(c,u)))
 return [dict(x) for x in c.execute(q.order_by(sites.c.name,groups.c.department,groups.c.name)).mappings()]
def profile_for(c,u):
 link=row(c,profile_links,profile_links.c.user_id==u['id']); p=row(c,profiles,profiles.c.id==link['profile_id']) if link else None
 return {k:p[k] for k in ('id','name','language','size','mode','speech')} if p else dict(id=None,name='Standard',language=u['language'],size='large',mode='guided',speech=True)

from contextlib import asynccontextmanager
@asynccontextmanager
async def lifespan(app):
 initialize(); yield
app=FastAPI(title='WorkAssist V0.9.0',version='0.9.0',lifespan=lifespan)
# Never echo submitted passwords or enrollment secrets in validation errors.
from fastapi.exceptions import RequestValidationError
from fastapi.exception_handlers import request_validation_exception_handler
from fastapi.responses import JSONResponse
@app.exception_handler(RequestValidationError)
async def validation_error(request:Request, exc:RequestValidationError):
 if request.url.path in ('/api/v1/login','/api/v1/password','/api/v1/enroll','/api/v1/users'):
  return JSONResponse({'detail':'Bitte prüfe deine Eingaben und die erforderliche Passwortlänge.'},status_code=422)
 return await request_validation_exception_handler(request,exc)

# All mutations use JSON and a custom header to prevent cross-origin form submission.
@app.middleware('http')
async def security(request:Request,call_next):
 if request.method in ('POST','PATCH','DELETE','PUT') and request.url.path.startswith('/api/') and request.headers.get('x-workassist')!='1':
  from fastapi.responses import JSONResponse
  response=JSONResponse({'detail':'Ungültige Anfrage.'},status_code=403)
 else: response=await call_next(request)
 response.headers['X-Content-Type-Options']='nosniff'; response.headers['Referrer-Policy']='no-referrer'; response.headers['X-Frame-Options']='DENY'
 response.headers['Content-Security-Policy']="default-src 'self'; img-src 'self' data:; media-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
 if request.url.path.startswith('/api/'): response.headers['Cache-Control']='no-store'
 elif request.url.path=='/' or request.url.path.startswith('/static/'): response.headers['Cache-Control']='no-cache'
 if os.getenv('COOKIE_SECURE','0')=='1': response.headers['Strict-Transport-Security']='max-age=31536000'
 return response

def current(request:Request):
 token=request.cookies.get('wa_session','')
 with engine.connect() as c:
  s=row(c,sessions,(sessions.c.token==digest(token)) & (sessions.c.expires>int(time.time()))) if token else None
  u=row(c,users,(users.c.id==s['uid']) & (users.c.active==True)) if s else None
  if not u: raise HTTPException(401,'Bitte anmelden.')
  return dict(u)
def require(*allowed):
 def dep(u=Depends(current)):
  if u['role'] not in allowed: raise HTTPException(403,'Dafür fehlt die Berechtigung.')
  return u
 return dep

def userout(u):
 with engine.connect() as c:
  d=row(c,devices,devices.c.user_id==u['id'])
  return {**{k:u[k] for k in ('id','username','role','active','language')},'username':d['name'] if d else u['username'],'device':bool(d),'groups':group_list(c,u),'profile':profile_for(c,u)}
class Login(BaseModel):
 username:str=Field(max_length=80); password:str=Field(max_length=256)
class PasswordChange(BaseModel):
 current_password:str=Field(max_length=256)
 new_password:str=Field(min_length=12,max_length=256)
class NewUser(Login):
 role:str; language:str='simple'; group_ids:list[str]=Field(default_factory=list,max_length=100)
class UserChange(BaseModel):
 active:bool
class Marker(BaseModel):
 kind:Literal['arrow','circle','number']; x:float=Field(ge=5,le=95); y:float=Field(ge=5,le=95); number:int=Field(default=1,ge=1,le=99)
class MediaRef(BaseModel):
 asset_id:str=Field(min_length=36,max_length=36); description:str=Field(min_length=1,max_length=2000); markers:list[Marker]=Field(default_factory=list,max_length=30)
class Step(BaseModel):
 title:str=Field(min_length=1,max_length=200); simple:str=Field(min_length=1,max_length=500); text:str=Field(max_length=4000); kind:str='instruction'; art:str='none'; media:list[MediaRef]=Field(default_factory=list,max_length=4)
class Content(BaseModel):
 documentation:Literal['session','view']='session'
 title:str=Field(min_length=1,max_length=200); category:str=Field(min_length=1,max_length=100); materials:list[str]=Field(default_factory=list,max_length=100); steps:list[Step]=Field(min_length=1,max_length=100)
class NewInstruction(Content):
 code:str=Field(min_length=1,max_length=40); group_id:str|None=None
class Save(Content):
 revision:int
class Transition(BaseModel):
 revision:int

def validate_media(c,d):
 # Batch length/hash check in the database; no binary bodies transferred to Python.
 refs=[m for step in d['steps'] for m in step.get('media',[])]
 ids={m['asset_id'] for m in refs}
 lookup={a['id']:a for a in c.execute(select(assets.c.id,assets.c.kind,assets.c.size,func.length(assets.c.data).label('actual_size'),media_integrity.c.sha256.label('expected_hash'),hash_expression(c,assets.c.data).label('actual_hash')).outerjoin(media_integrity,assets.c.id==media_integrity.c.asset_id).where(assets.c.id.in_(ids))).mappings()} if ids else {}
 for step in d['steps']:
  seen=set()
  for m in step.get('media',[]):
   a=lookup.get(m['asset_id'])
   if not a or a['size']<=0 or a['actual_size']!=a['size'] or not a['expected_hash'] or a['actual_hash']!=a['expected_hash'] or m['asset_id'] in seen or (m['markers'] and a['kind']!='image'):
    raise HTTPException(422,'Medium fehlt, ist unvollständig oder enthält ungültige Bildmarkierungen.')
   nonempty(m['description'],'Medienbeschreibung')
   seen.add(m['asset_id'])

def has_visible_content(value):
 # Letters, numbers, punctuation or symbols; combining marks alone, controls,
 # zero-width characters, blank Braille and Hangul fillers are not content.
 blank={'\u115f','\u1160','\u3164','\uffa0','\u2800'}
 return any(unicodedata.category(ch)[0] in 'LNPS' and ch not in blank for ch in value)

def nonempty(value, label):
 value=unicodedata.normalize('NFC',value).strip()
 if not has_visible_content(value): raise HTTPException(422,f'{label} muss sichtbaren Inhalt enthalten.')
 return value

def validated(d, strict=False):
 d['title']=nonempty(d['title'],'Titel'); d['category']=nonempty(d['category'],'Kategorie')
 d['materials']=[nonempty(x,'Material oder Werkzeug') for x in d['materials']]
 if any(len(x)>500 for x in d['materials']): raise HTTPException(422,'Material- oder Werkzeugbezeichnung zu lang (max. 500 Zeichen).')
 for st in d['steps']:
  st['title']=nonempty(st['title'],'Schritttitel'); st['simple']=nonempty(st['simple'],'Einfaches Deutsch')
  if strict and (st['title']=='Neuer Arbeitsschritt' or st['simple']=='Beschreibe die Tätigkeit.'):
   raise HTTPException(422,'Bitte alle Arbeitsschritte vollständig beschreiben.')
 if strict and d['title']=='Neue Arbeitsanleitung': raise HTTPException(422,'Bitte einen aussagekräftigen Titel eingeben.')
 if d.get('documentation')=='view' and any(s['kind']!='instruction' for s in d['steps']): raise HTTPException(422,'Kontroll- und Sicherheitsschritte benötigen den geführten Arbeitsmodus.')
 for s in d['steps']:
  if s['kind'] not in ('instruction','check','safety') or s['art'] not in ('none','box','screws','closed'): raise HTTPException(422,'Ungültiger Schritttyp oder Illustration.')
 return d

def versionout(v,code=None,c=None):
 content=json.loads(v['content']); content.setdefault('documentation','session')
 # Media metadata is read from immutable assets, not from client-supplied values.
 ids={m['asset_id'] for step in content['steps'] for m in step.get('media',[])}
 if ids:
  lookup={a['id']:dict(a) for a in c.execute(select(*asset_columns).where(assets.c.id.in_(ids))).mappings()}
  for step in content['steps']:
   for m in step.get('media',[]):
    if m['asset_id'] in lookup: m['asset']=lookup[m['asset_id']]
 return {**{k:v[k] for k in ('id','instruction_id','number','state','author','reviewer','updated','revision')},'code':code,'group_id':instruction_group(c,v['instruction_id']),'content':content}

@app.get('/health/live')
def live(): return {'status':'ok'}
@app.get('/health/ready')
def ready():
 with engine.connect() as c: c.execute(select(users.c.id).limit(1))
 return {'status':'ok'}
@app.post('/api/v1/login')
def login(p:Login,response:Response,request:Request):
 source=request.client.host if request.client else 'unknown'
 reserve_attempt(engine,auth_attempts,'login-source',source,120)
 reservation=reserve_attempt(engine,auth_attempts,'login-account',p.username.strip().casefold(),10)
 with engine.connect() as c:
  u=row(c,users,users.c.username==p.username.strip())
 # Hash outside write transaction; recheck under lock to prevent login racing deactivation.
 valid=verify(p.password,u['password'] if u else DUMMY_HASH)
 if not u or not valid: raise HTTPException(401,'Anmeldung nicht möglich.')
 with lifecycle_write() as c:
  fresh=c.execute(select(users).where(users.c.id==u['id']).with_for_update()).mappings().first()
  if not fresh or not fresh['active'] or fresh['password']!=u['password'] or row(c,devices,devices.c.user_id==u['id']): raise HTTPException(401,'Anmeldung nicht möglich.')
  u=fresh
  c.execute(sessions.delete().where(sessions.c.expires<=int(time.time())))
  if request.cookies.get('wa_session'): c.execute(sessions.delete().where(sessions.c.token==digest(request.cookies['wa_session'])))
  token=secrets.token_urlsafe(32); c.execute(insert(sessions).values(token=digest(token),uid=u['id'],expires=int(time.time())+8*3600))
  response.set_cookie('wa_session',token,httponly=True,samesite='strict',secure=os.getenv('COOKIE_SECURE','0')=='1',max_age=8*3600)
 clear_attempt(engine,auth_attempts,reservation)
 return userout(u)
@app.post('/api/v1/logout')
def logout(request:Request,response:Response):
 with lifecycle_write() as c:
  token=digest(request.cookies.get('wa_session','')); session=row(c,sessions,sessions.c.token==token)
  if session: c.execute(update(devices).where(devices.c.user_id==session['uid']).values(registered=False))
  c.execute(sessions.delete().where(sessions.c.token==token))
 response.delete_cookie('wa_session'); return {'ok':True}
@app.post('/api/v1/password')
def change_password(p:PasswordChange,request:Request,response:Response,u=Depends(current)):
 # Device-only identities have no personal password and must never acquire one.
 with engine.connect() as c:
  if row(c,devices,devices.c.user_id==u['id']): raise HTTPException(403,'Gemeinsame Arbeitsplätze haben kein persönliches Passwort.')
 reserve_attempt(engine,auth_attempts,'password-source',request.client.host if request.client else 'unknown',120)
 reservation=reserve_attempt(engine,auth_attempts,'password-account',u['id'],10)
 if not verify(p.current_password,u['password']): raise HTTPException(422,'Das aktuelle Passwort stimmt nicht.')
 if p.current_password==p.new_password or not p.new_password.strip(): raise HTTPException(422,'Bitte ein anderes, nicht leeres Passwort wählen.')
 new_hash=pw_hash(p.new_password)
 with lifecycle_write() as c:
  fresh=c.execute(select(users).where(users.c.id==u['id']).with_for_update()).mappings().first()
  if not fresh or not fresh['active'] or fresh['password']!=u['password'] or not row(c,sessions,(sessions.c.uid==u['id']) & (sessions.c.token==digest(request.cookies.get('wa_session',''))) & (sessions.c.expires>int(time.time()))): raise HTTPException(401,'Bitte erneut anmelden.')
  c.execute(update(users).where(users.c.id==u['id']).values(password=new_hash))
  c.execute(sessions.delete().where(sessions.c.uid==u['id']))
  event(c,u['id'],'password_changed',u['id'])
 response.delete_cookie('wa_session',httponly=True,samesite='strict',secure=os.getenv('COOKIE_SECURE','0')=='1')
 clear_attempt(engine,auth_attempts,reservation)
 return {'ok':True}
@app.get('/api/v1/me')
def me(u=Depends(current)): return userout(u)
@app.get('/api/v1/published')
def published(u=Depends(current)):
 with engine.connect() as c:
  out=[]
  for i in c.execute(select(instructions).join(scopes,instructions.c.id==scopes.c.instruction_id).where(instructions.c.published.is_not(None),scopes.c.group_id.in_(group_ids(c,u)))).mappings():
   if i['published']:
    v=row(c,versions,(versions.c.id==i['published']) & (versions.c.state=='published'))
    if v and content_is_valid(c,v,i): out.append(versionout(v,i['code'],c))
  return out
@app.get('/api/v1/published/{instruction_id}')
def published_one(instruction_id:str,u=Depends(current)):
 with engine.connect() as c:
  i=must(row(c,instructions,instructions.c.id==instruction_id)); check_scope(c,u,instruction_id); v=must(row(c,versions,(versions.c.id==i['published']) & (versions.c.state=='published')))
  if not content_is_valid(c,v,i): raise HTTPException(404,'Anleitung muss fachlich überprüft werden.')
  return versionout(v,i['code'],c)
@app.get('/api/v1/versions')
def list_versions(u=Depends(require('editor','reviewer'))):
 with engine.connect() as c:
  return [versionout(v,row(c,instructions,instructions.c.id==v['instruction_id'])['code'],c) for v in c.execute(select(versions).join(scopes,versions.c.instruction_id==scopes.c.instruction_id).where(scopes.c.group_id.in_(group_ids(c,u))).order_by(versions.c.updated.desc())).mappings()]
@app.post('/api/v1/instructions',status_code=201)
def create(p:NewInstruction,u=Depends(require('editor'))):
 d=validated(p.model_dump(exclude={'code','group_id'})); code=nonempty(p.code,'Anleitungsnummer'); i=uid(); v=uid()
 try:
  with engine.begin() as c:
   g=choose_group(c,u,p.group_id); validate_media(c,d); check_media_scope(c,d,g)
   c.execute(insert(scopes).values(instruction_id=i,group_id=g))
   c.execute(insert(instructions).values(id=i,code=code,published=None)); c.execute(insert(versions).values(id=v,instruction_id=i,number=1,state='draft',content=json.dumps(d,ensure_ascii=False),author=u['id'],updated=now(),revision=1)); event(c,u['id'],'create',v)
 except IntegrityError: raise HTTPException(409,'Anleitungsnummer bereits vergeben.')
 return {'id':v,'instruction_id':i}
@app.patch('/api/v1/versions/{v}')
def save(v:str,p:Save,u=Depends(require('editor'))):
 d=validated(p.model_dump(exclude={'revision'}))
 with lifecycle_write() as c:
  old,parent=locked_version(c,v,u)
  if old['state']!='draft' or old['author']!=u['id']: raise HTTPException(403,'Nur eigene Entwürfe sind bearbeitbar.')
  validate_media(c,d); check_media_scope(c,d,instruction_group(c,old['instruction_id']))
  result=c.execute(update(versions).where((versions.c.id==v)&(versions.c.revision==p.revision)&(versions.c.state=='draft')).values(content=json.dumps(d,ensure_ascii=False),revision=p.revision+1,updated=now()).returning(versions.c.id))
  if result.scalar_one_or_none() is None: raise HTTPException(409,'Stand geändert. Bitte neu laden.')
  event(c,u['id'],'save',v)
 return {'revision':p.revision+1}
@contextmanager
def lifecycle_write():
 # Serialize writes in SQLite; PostgreSQL locks the instruction row below.
 with engine.begin() as c:
  if engine.dialect.name=='sqlite': c.exec_driver_sql('BEGIN IMMEDIATE')
  yield c

def locked_version(c,v,u):
 first=must(row(c,versions,versions.c.id==v))
 i=first['instruction_id']; check_scope(c,u,i)
 parent=must(c.execute(select(instructions).where(instructions.c.id==i).with_for_update()).mappings().first())
 return must(row(c,versions,versions.c.id==v)),parent

def publication_content(old,parent):
 code=nonempty(parent['code'],'Anleitungsnummer')
 if code=='AA-': raise HTTPException(422,'Bitte eine vollständige Anleitungsnummer eingeben.')
 try: data=Content.model_validate(json.loads(old['content'])).model_dump()
 except (ValidationError,ValueError): raise HTTPException(422,'Die Anleitung enthält ungültige Inhalte. Bitte zur Überarbeitung zurückgeben.')
 return validated(data,strict=True)

def validate_release(c,old,parent):
 if old['instruction_id']!=parent['id']: raise HTTPException(422,'Ungültiger Revisionsverweis.')
 data=publication_content(old,parent); validate_media(c,data); check_media_scope(c,data,instruction_group(c,parent['id']))

def content_is_valid(c,old,parent):
 try: validate_release(c,old,parent); return True
 except HTTPException: return False

@app.get('/api/v1/published/{instruction_id}/status')
def publication_status(instruction_id:str,version:str,u=Depends(current)):
 with engine.connect() as c:
  parent=must(row(c,instructions,instructions.c.id==instruction_id)); check_scope(c,u,instruction_id)
  old=must(row(c,versions,(versions.c.id==version)&(versions.c.instruction_id==instruction_id)))
  if old['state'] not in ('published','archived','withdrawn'): raise HTTPException(404,'Nicht gefunden.')
  state='current' if parent['published']==version and old['state']=='published' and content_is_valid(c,old,parent) else 'invalid' if parent['published']==version and old['state']=='published' else 'withdrawn' if old['state']=='withdrawn' or not parent['published'] else 'updated'
  return {'status':state}

@app.post('/api/v1/versions/{v}/new-revision')
def new_revision(v:str,u=Depends(require('editor'))):
 try:
  with lifecycle_write() as c:
   old,parent=locked_version(c,v,u); i=old['instruction_id']
   allv=c.execute(select(versions).where(versions.c.instruction_id==i)).mappings().all()
   latest=max(allv,key=lambda x:x['number'])
   if not (old['state']=='published' and parent['published']==v or old['state']=='withdrawn' and parent['published'] is None and latest['id']==v): raise HTTPException(409,'Nur die aktuelle oder zuletzt zurückgezogene Version ist Ausgangspunkt.')
   if any(x['state'] in ('draft','review','approved') for x in allv): raise HTTPException(409,'Es existiert bereits eine offene Revision.')
   new=uid(); c.execute(insert(versions).values(id=new,instruction_id=i,number=max(x['number'] for x in allv)+1,state='draft',content=old['content'],author=u['id'],updated=now(),revision=1)); event(c,u['id'],'new_revision',new)
 except IntegrityError: raise HTTPException(409,'Revision wurde bereits erstellt.')
 return {'id':new}
@app.post('/api/v1/versions/{v}/{action}')
def transition(v:str,action:str,p:Transition,u=Depends(require('editor','reviewer'))):
 with lifecycle_write() as c:
  old,parent=locked_version(c,v,u); state=old['state']; role=u['role']; actor=u['id']; vals={}
  if action=='submit' and state=='draft' and role=='editor' and old['author']==actor: target='review'
  elif action in ('approve','return') and state=='review' and role=='reviewer' and old['author']!=actor:
   target='approved' if action=='approve' else 'draft'; vals['reviewer']=actor if action=='approve' else None
  elif action=='publish' and state=='approved' and role=='reviewer' and old['author']!=actor: target='published'
  elif action=='withdraw' and state=='published' and role=='reviewer': target='withdrawn'
  else: raise HTTPException(403,'Dieser Statuswechsel ist nicht erlaubt.')
  if action in ('submit','approve','publish'): validate_release(c,old,parent)
  if action=='withdraw' and parent['published']!=v: raise HTTPException(409,'Die Version ist nicht mehr aktuell.')
  r=c.execute(update(versions).where((versions.c.id==v)&(versions.c.revision==p.revision)&(versions.c.state==state)).values(state=target,revision=p.revision+1,updated=now(),**vals).returning(versions.c.id))
  if r.scalar_one_or_none() is None: raise HTTPException(409,'Stand geändert. Bitte neu laden.')
  if target=='published':
   i=must(row(c,instructions,instructions.c.id==old['instruction_id']))
   if i['published']: c.execute(update(versions).where(versions.c.id==i['published']).values(state='archived',updated=now(),revision=versions.c.revision+1))
   c.execute(update(instructions).where(instructions.c.id==i['id']).values(published=v))
  if target=='withdrawn': c.execute(update(instructions).where((instructions.c.id==old['instruction_id'])&(instructions.c.published==v)).values(published=None))
  event(c,actor,action,v)
 return {'state':target,'revision':p.revision+1}
@app.get('/api/v1/users')
def list_users(u=Depends(require('admin'))):
 with engine.connect() as c: rows=c.execute(select(users).where(~users.c.id.in_(select(devices.c.user_id)))).mappings().all()
 return [userout(x) for x in rows]
@app.post('/api/v1/users',status_code=201)
def add_user(p:NewUser,u=Depends(require('admin'))):
 if p.role not in roles or p.language not in ('simple','normal') or len(p.password)<12 or not p.username.strip(): raise HTTPException(422,'Rolle, Sprache oder Passwort ungültig (mindestens 12 Zeichen).')
 i=uid()
 try:
  with engine.begin() as c:
   c.execute(insert(users).values(id=i,username=p.username.strip(),password=pw_hash(p.password),role=p.role,active=True,language=p.language)); set_members(c,i,p.group_ids); event(c,u['id'],'user_create',i)
 except IntegrityError: raise HTTPException(409,'Benutzername bereits vorhanden.')
 return {'id':i}
@app.patch('/api/v1/users/{i}')
def change_user(i:str,p:UserChange,u=Depends(require('admin'))):
 if i==u['id']: raise HTTPException(422,'Eigenes Konto kann nicht deaktiviert werden.')
 with lifecycle_write() as c:
  must(row(c,users,users.c.id==i))
  if row(c,devices,devices.c.user_id==i): raise HTTPException(404,'Nicht gefunden.')
  c.execute(update(users).where(users.c.id==i).values(active=p.active)); c.execute(sessions.delete().where(sessions.c.uid==i)); event(c,u['id'],'user_status',i)
 return {'ok':True}
@app.get('/api/v1/audit')
def get_audit(u=Depends(require('admin'))):
 with engine.connect() as c: return [dict(x) for x in c.execute(select(audit).order_by(audit.c.at.desc()).limit(100)).mappings()]
# Media are immutable; version content contains references and independent annotations.
asset_columns=[assets.c[k] for k in ('id','title','mime','kind','size','width','height','created')]
MAX_MEDIA=32*1024*1024
Image.MAX_IMAGE_PIXELS=24_000_000

def inspect_media(data,mime):
 if mime in ('image/jpeg','image/png','image/webp'):
  if len(data)>8*1024*1024: raise HTTPException(413,'Bilder dürfen höchstens 8 MB gross sein.')
  try:
   with Image.open(io.BytesIO(data)) as im:
    if im.format!={'image/jpeg':'JPEG','image/png':'PNG','image/webp':'WEBP'}[mime] or im.width*im.height>24_000_000 or getattr(im,'is_animated',False): raise ValueError()
    im=ImageOps.exif_transpose(im); im.load(); im.thumbnail((2400,2400)); out=io.BytesIO()
    im.convert('RGB').save(out,format='JPEG',quality=88,optimize=True)
    return out.getvalue(),'image/jpeg','image',im.width,im.height
  except (OSError,ValueError,Image.DecompressionBombError,UnidentifiedImageError): raise HTTPException(422,'Dieses Bild konnte nicht gelesen werden.')
 allowed={'video/mp4':('video',('mov','mp4')),'video/webm':('video',('webm','matroska')),'audio/webm':('audio',('webm','matroska')),'audio/ogg':('audio',('ogg',)),'audio/mpeg':('audio',('mp3',)),'audio/wav':('audio',('wav',)),'audio/mp4':('audio',('mov','mp4'))}
 if mime not in allowed: raise HTTPException(415,'Dateiformat nicht unterstützt.')
 kind,formats=allowed[mime]
 try:
  with tempfile.NamedTemporaryFile() as f:
   f.write(data); f.flush()
   r=subprocess.run(['ffprobe','-v','error','-protocol_whitelist','file,pipe','-format_whitelist',','.join(formats),'-show_entries','format=format_name:stream=codec_type','-of','json',f.name],capture_output=True,timeout=8,check=True)
   info=json.loads(r.stdout); actual=info['format']['format_name'].split(','); types={x.get('codec_type') for x in info.get('streams',[])}
   if not set(actual).intersection(formats) or kind not in types or (kind=='audio' and 'video' in types): raise ValueError()
 except FileNotFoundError: raise HTTPException(503,'Medienprüfung nicht installiert (ffprobe).')
 except (ValueError,KeyError,subprocess.SubprocessError): raise HTTPException(422,'Die Audio- oder Videodatei konnte nicht geprüft werden.')
 return data,mime,kind,None,None

@app.get('/api/v1/media')
def media_list(u=Depends(require('editor','reviewer'))):
 with engine.connect() as c: return [dict(a) for a in c.execute(select(*asset_columns,media_scopes.c.group_id).join(media_scopes,assets.c.id==media_scopes.c.asset_id).where(media_scopes.c.group_id.in_(group_ids(c,u))).order_by(assets.c.created.desc())).mappings()]
@app.post('/api/v1/media',status_code=201)
async def media_upload(request:Request,title:str,group_id:str|None=None,u=Depends(require('editor'))):
 title=title.strip()
 if not title or len(title)>200: raise HTTPException(422,'Bitte einen Mediennamen angeben.')
 with engine.connect() as c: choose_group(c,u,group_id)
 length=request.headers.get('content-length')
 if length and length.isdecimal() and len(length)<21 and int(length)>MAX_MEDIA: raise HTTPException(413,'Datei zu gross (maximal 32 MB).')
 mime=request.headers.get('content-type','').split(';')[0].lower()
 mime={'audio/x-wav':'audio/wav','audio/wave':'audio/wav','audio/x-m4a':'audio/mp4'}.get(mime,mime)
 buf=bytearray()
 async for chunk in request.stream():
  if len(buf)+len(chunk)>MAX_MEDIA: raise HTTPException(413,'Datei zu gross (maximal 32 MB).')
  buf.extend(chunk)
 if not buf: raise HTTPException(422,'Datei ist leer.')
 from starlette.concurrency import run_in_threadpool
 data,mime,kind,w,h=await run_in_threadpool(inspect_media,bytes(buf),mime)
 i=uid(); meta=dict(id=i,title=title,mime=mime,kind=kind,size=len(data),width=w,height=h,created=now())
 with engine.begin() as c:
  g=choose_group(c,u,group_id); c.execute(insert(assets).values(**meta,data=data,author=u['id'])); c.execute(insert(media_integrity).values(asset_id=i,sha256=hashlib.sha256(data).hexdigest())); c.execute(insert(media_scopes).values(asset_id=i,group_id=g)); event(c,u['id'],'media_upload',i)
 return {**meta,'group_id':g}
@app.get('/api/v1/media/{i}/file')
def media_file(i:str,request:Request,version:str|None=None,u=Depends(require('editor','reviewer','player'))):
 with engine.connect() as c:
  g=c.execute(select(media_scopes.c.group_id).where(media_scopes.c.asset_id==i)).scalar_one_or_none()
  if g not in group_ids(c,u): raise HTTPException(404,'Medium nicht gefunden.')
  if u['role']=='player':
   v=must(row(c,versions,(versions.c.id==version)&(versions.c.state=='published')))
   check_scope(c,u,v['instruction_id']); parent=must(row(c,instructions,instructions.c.id==v['instruction_id']))
   if parent['published']!=version or not content_is_valid(c,v,parent) or not any(m['asset_id']==i for s in json.loads(v['content'])['steps'] for m in s.get('media',[])): raise HTTPException(404,'Medium nicht gefunden.')
  a=must(c.execute(select(assets.c.size,assets.c.mime,func.length(assets.c.data).label('actual_size'),media_integrity.c.sha256.label('expected_hash'),hash_expression(c,assets.c.data).label('actual_hash')).outerjoin(media_integrity,assets.c.id==media_integrity.c.asset_id).where(assets.c.id==i)).mappings().first()); n=a['size']; mime=a['mime']
  if n<=0 or a['actual_size']!=n or not a['expected_hash'] or a['actual_hash']!=a['expected_hash']: raise HTTPException(404,'Medium fehlt oder ist beschädigt.')
  headers={'Accept-Ranges':'bytes','Content-Disposition':'inline'}
  range_=request.headers.get('range')
  if range_:
   match=re.fullmatch(r'bytes=(\d*)-(\d*)',range_)
   if match and (match[1] or match[2]):
    if max(len(match[1]),len(match[2]))>20: return Response(status_code=416,headers={**headers,'Content-Range':f'bytes */{n}'})
    start=int(match[1]) if match[1] else max(0,n-int(match[2])); end=min(n-1,int(match[2])) if match[1] and match[2] else n-1
    if 0<=start<=end<n:
     part=c.execute(select(func.substr(assets.c.data,start+1,end-start+1)).where(assets.c.id==i)).scalar_one()
     return Response(bytes(part),206,headers={**headers,'Content-Range':f'bytes {start}-{end}/{n}'},media_type=mime)
   return Response(status_code=416,headers={**headers,'Content-Range':f'bytes */{n}'})
  data=c.execute(select(assets.c.data).where(assets.c.id==i)).scalar_one()
  return Response(bytes(data),media_type=mime,headers=headers)

# Organization, assistance settings and device enrollment.
class SiteIn(BaseModel):
 name:str=Field(min_length=1,max_length=160)
class GroupIn(SiteIn):
 site_id:str; department:str=Field(min_length=1,max_length=160)
class ProfileIn(SiteIn):
 language:Literal['simple','normal']='simple'; size:Literal['normal','large','xl']='large'; mode:Literal['guided','checklist','compact']='guided'; speech:bool=True
class Assignment(BaseModel):
 group_ids:list[str]=Field(max_length=100); profile_id:str|None=None
class DeviceIn(SiteIn):
 group_id:str; profile_id:str|None=None
class DeviceStatus(BaseModel):
 active:bool
class Enroll(BaseModel):
 code:str=Field(min_length=20,max_length=100)

def set_members(c,i,ids):
 ids=set(ids)
 for g in ids: must(row(c,groups,groups.c.id==g))
 c.execute(members.delete().where(members.c.user_id==i))
 for g in ids: c.execute(insert(members).values(user_id=i,group_id=g))
def set_profile(c,i,p):
 if p: must(row(c,profiles,profiles.c.id==p))
 c.execute(profile_links.delete().where(profile_links.c.user_id==i))
 if p: c.execute(insert(profile_links).values(user_id=i,profile_id=p))
def nonblank(s):
 return nonempty(s,'Name')
@app.get('/api/v1/groups')
def my_groups(u=Depends(current)):
 with engine.connect() as c: return group_list(c,None if u['role']=='admin' else u)
@app.get('/api/v1/organization')
def organization(u=Depends(require('admin'))):
 with engine.connect() as c:
  return {'sites':[dict(x) for x in c.execute(select(sites).order_by(sites.c.name)).mappings()], 'groups':group_list(c), 'profiles':[dict(x) for x in c.execute(select(profiles).order_by(profiles.c.name)).mappings()], 'devices':[{'id':d['id'],'name':d['name'],'registered':bool(row(c,sessions,(sessions.c.uid==d['user_id'])&(sessions.c.expires>int(time.time())))), 'active':bool(row(c,users,users.c.id==d['user_id'])['active']),'group_ids':list(group_ids(c,{'id':d['user_id']})),'profile':profile_for(c,row(c,users,users.c.id==d['user_id']))} for d in c.execute(select(devices)).mappings()]}
@app.post('/api/v1/sites',status_code=201)
def site_add(p:SiteIn,u=Depends(require('admin'))):
 i=uid()
 try:
  with engine.begin() as c: c.execute(insert(sites).values(id=i,name=nonblank(p.name))); event(c,u['id'],'site_create',i)
 except IntegrityError: raise HTTPException(409,'Standort bereits vorhanden.')
 return {'id':i}
@app.post('/api/v1/groups',status_code=201)
def group_add(p:GroupIn,u=Depends(require('admin'))):
 i=uid()
 try:
  with engine.begin() as c:
   must(row(c,sites,sites.c.id==p.site_id)); c.execute(insert(groups).values(id=i,site_id=p.site_id,department=nonblank(p.department),name=nonblank(p.name))); event(c,u['id'],'group_create',i)
 except IntegrityError: raise HTTPException(409,'Arbeitsgruppe bereits vorhanden.')
 return {'id':i}
@app.post('/api/v1/profiles',status_code=201)
def profile_add(p:ProfileIn,u=Depends(require('admin'))):
 i=uid()
 try:
  with engine.begin() as c: c.execute(insert(profiles).values(id=i,**{**p.model_dump(),'name':nonblank(p.name)})); event(c,u['id'],'profile_create',i)
 except IntegrityError: raise HTTPException(409,'Profilname bereits vorhanden.')
 return {'id':i}
@app.patch('/api/v1/profiles/{i}')
def profile_update(i:str,p:ProfileIn,u=Depends(require('admin'))):
 try:
  with engine.begin() as c:
   must(row(c,profiles,profiles.c.id==i)); c.execute(update(profiles).where(profiles.c.id==i).values(**{**p.model_dump(),'name':nonblank(p.name)})); event(c,u['id'],'profile_update',i)
 except IntegrityError: raise HTTPException(409,'Profilname bereits vorhanden.')
 return {'ok':True}
@app.patch('/api/v1/users/{i}/assignments')
def assign_user(i:str,p:Assignment,u=Depends(require('admin'))):
 with engine.begin() as c:
  must(row(c,users,users.c.id==i))
  if row(c,devices,devices.c.user_id==i): raise HTTPException(404,'Nicht gefunden.')
  set_members(c,i,p.group_ids); set_profile(c,i,p.profile_id); event(c,u['id'],'assign_user',i)
 return {'ok':True}
def new_code(c,i):
 code=secrets.token_urlsafe(24)
 c.execute(update(devices).where(devices.c.id==i).values(code_hash=digest(code),code_expires=int(time.time())+600,registered=False))
 return code
@app.post('/api/v1/workstations',status_code=201)
def workstation_add(p:DeviceIn,u=Depends(require('admin'))):
 i=uid(); account=uid()
 with engine.begin() as c:
  must(row(c,groups,groups.c.id==p.group_id)); c.execute(insert(users).values(id=account,username='device-'+account,password=pw_hash(secrets.token_urlsafe(32)),role='player',active=True,language='simple'))
  c.execute(insert(devices).values(id=i,name=nonblank(p.name),user_id=account,registered=False)); set_members(c,account,[p.group_id]); set_profile(c,account,p.profile_id); code=new_code(c,i); event(c,u['id'],'device_create',i)
 return {'id':i,'code':code,'expires_in':600}
@app.patch('/api/v1/workstations/{i}/assignments')
def workstation_assign(i:str,p:DeviceIn,u=Depends(require('admin'))):
 with lifecycle_write() as c:
  d=must(c.execute(select(devices).where(devices.c.id==i).with_for_update()).mappings().first()); set_members(c,d['user_id'],[p.group_id]); set_profile(c,d['user_id'],p.profile_id); c.execute(update(devices).where(devices.c.id==i).values(name=nonblank(p.name))); event(c,u['id'],'device_assign',i)
 return {'ok':True}
@app.patch('/api/v1/workstations/{i}/status')
def workstation_status(i:str,p:DeviceStatus,u=Depends(require('admin'))):
 with lifecycle_write() as c:
  d=must(c.execute(select(devices).where(devices.c.id==i).with_for_update()).mappings().first()); c.execute(update(users).where(users.c.id==d['user_id']).values(active=p.active)); c.execute(sessions.delete().where(sessions.c.uid==d['user_id'])); c.execute(update(devices).where(devices.c.id==i).values(registered=False,code_hash=None,code_expires=None)); event(c,u['id'],'device_status',i)
 return {'ok':True}
@app.post('/api/v1/workstations/{i}/code')
def workstation_code(i:str,u=Depends(require('admin'))):
 with lifecycle_write() as c:
  d=must(c.execute(select(devices).where(devices.c.id==i).with_for_update()).mappings().first()); account=must(row(c,users,users.c.id==d['user_id']))
  if not account['active']: raise HTTPException(409,'Arbeitsplatz zuerst aktivieren.')
  c.execute(sessions.delete().where(sessions.c.uid==d['user_id'])); code=new_code(c,i); event(c,u['id'],'device_code',i)
 return {'code':code,'expires_in':600}
@app.post('/api/v1/enroll')
def enroll(p:Enroll,response:Response,request:Request):
 reserve_attempt(engine,auth_attempts,'enroll-source',request.client.host if request.client else 'unknown',30)
 with lifecycle_write() as c:
  h=digest(p.code.strip()); d=c.execute(select(devices).where((devices.c.code_hash==h)&(devices.c.code_expires>int(time.time()))).with_for_update()).mappings().first()
  if not d: raise HTTPException(401,'Code ungültig oder abgelaufen.')
  account=row(c,users,(users.c.id==d['user_id'])&(users.c.active==True))
  if not account: raise HTTPException(401,'Arbeitsplatz nicht verfügbar.')
  r=c.execute(update(devices).where((devices.c.id==d['id'])&(devices.c.code_hash==h)&(devices.c.code_expires>int(time.time()))).values(code_hash=None,code_expires=None,registered=True).returning(devices.c.id))
  if r.scalar_one_or_none() is None: raise HTTPException(401,'Code bereits verwendet.')
  c.execute(sessions.delete().where(sessions.c.expires<=int(time.time())))
  if request.cookies.get('wa_session'): c.execute(sessions.delete().where(sessions.c.token==digest(request.cookies['wa_session'])))
  token=secrets.token_urlsafe(32); expires=30*86400
  c.execute(insert(sessions).values(token=digest(token),uid=account['id'],expires=int(time.time())+expires))
  response.set_cookie('wa_session',token,httponly=True,samesite='strict',secure=os.getenv('COOKIE_SECURE','0')=='1',max_age=expires)
 return userout(account)

from app.export_routes import register_exports
import sys
register_exports(app, sys.modules[__name__])
from app.resource_catalog import register_resources
register_resources(app, sys.modules[__name__])

app.mount('/static',StaticFiles(directory=BASE/'static'),name='static')
@app.get('/',include_in_schema=False)
def index(): return FileResponse(BASE/'static/index.html')
