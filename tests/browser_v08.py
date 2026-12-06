"""Actual browser smoke test for V0.8; isolated SQLite and local server only."""
import os, subprocess, sys, tempfile, time, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8766'
with tempfile.TemporaryDirectory(prefix='wa-browser-v08-') as tmp:
 env={**os.environ,'BOOTSTRAP_PASSWORD':'Browser-Only-12345','DEMO_DATA':'1','COOKIE_SECURE':'0','DATABASE_URL':'sqlite:///'+str(Path(tmp)/'test.db'),'PUBLIC_BASE_URL':BASE}
 process=subprocess.Popen([sys.executable,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8766'],cwd=ROOT,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  for _ in range(60):
   try: urllib.request.urlopen(BASE+'/health/ready',timeout=1);break
   except Exception: time.sleep(.2)
  else: raise RuntimeError('Testserver nicht erreichbar')
  with sync_playwright() as pw:
   browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox']);page=browser.new_page(accept_downloads=True);errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto(BASE)
   def click(n):page.get_by_role('button',name=n,exact=True).click()
   def login(n):page.get_by_label('Benutzername').fill(n);page.get_by_label('Passwort').fill('Browser-Only-12345');click('Anmelden')
   login('redaktion');page.get_by_role('heading',name='Arbeitsanleitungen').wait_for()
   click('Material und Werkzeuge');page.get_by_role('heading',name='Material und Werkzeuge').wait_for();page.get_by_label('Bezeichnung').fill('Testschraube');click('Speichern');page.get_by_text('Stammdaten gespeichert.').wait_for();click('Arbeitsanleitungen');click('Neue Anleitung');page.get_by_label('Anleitungsnummer').fill('AA-V08');page.get_by_label('Titel',exact=True).fill('QR-Test');page.get_by_label('Titel des Arbeitsschrittes').fill('Teil bereitstellen');page.get_by_label('Einfaches Deutsch').fill('Hole das Teil.');page.get_by_label('Menge (optional)').fill('4');click('In Liste übernehmen');assert 'Testschraube' in page.get_by_label('Materialien und Werkzeuge (eine Zeile pro Eintrag)').input_value();click('Speichern');page.get_by_text('Entwurf gespeichert.').wait_for();click('Zur Prüfung');page.get_by_text('In Prüfung',exact=True).wait_for();click('Abmelden')
   login('pruefung');page.get_by_role('row').filter(has_text='QR-Test').get_by_role('button',name='Öffnen').click();click('Freigeben');page.get_by_text('Freigegeben',exact=True).wait_for();page.get_by_role('row').filter(has_text='QR-Test').get_by_role('button',name='Öffnen').click();click('Veröffentlichen');page.get_by_role('row').filter(has_text='QR-Test').get_by_text('Veröffentlicht').wait_for();page.get_by_role('row').filter(has_text='QR-Test').get_by_role('button',name='Öffnen').click()
   for name in ('PDF – vollständige Anleitung','Arbeitsplatzetikett','QR-Code (PNG)','Datenpaket (ZIP)'):
    with page.expect_download() as d:click(name)
    assert d.value.failure() is None
   inst=page.evaluate("async()=>{let r=await fetch('/api/v1/published');return (await r.json()).find(x=>x.content.title==='QR-Test').instruction_id}")
   click('Abmelden');page.goto(BASE+'/#anleitung='+inst);login('arbeit');page.get_by_role('heading',name='QR-Test').wait_for();page.get_by_label('4 Testschraube').check();click('Arbeit starten');page.get_by_role('heading',name='Hole das Teil.').wait_for();click('Erledigt – weiter');page.get_by_role('heading',name='Fertig!').wait_for();click('Neue Aufgabe');click('QR-Code öffnen');page.get_by_label('Link zur Arbeitsanleitung').fill(BASE+'/#anleitung='+inst);click('Anleitung öffnen');page.get_by_role('heading',name='QR-Test').wait_for();assert not errors,errors;browser.close()
  print('V0.8 Browser-Smoke-Test erfolgreich.')
 finally:process.terminate();process.wait(timeout=10)
