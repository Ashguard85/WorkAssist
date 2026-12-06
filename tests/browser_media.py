import os, subprocess, tempfile, time, urllib.request, io
from PIL import Image
from pathlib import Path
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
(root/'test-output').mkdir(exist_ok=True)
env={**os.environ,'BOOTSTRAP_PASSWORD':'Demo-Only-123456','DEMO_DATA':'1','DATABASE_URL':'sqlite:///'+str(Path(tempfile.mkdtemp())/'browser.db')}
p=subprocess.Popen(['python','-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8765'],cwd=root,env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
 for _ in range(50):
  try: urllib.request.urlopen('http://127.0.0.1:8765/health/ready',timeout=1);break
  except Exception: time.sleep(.2)
 else: raise RuntimeError('Testserver nicht erreichbar')
 with sync_playwright() as pw:
  b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH') or None,args=['--no-sandbox']); page=b.new_page(viewport={'width':1280,'height':800}); errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  page.goto('http://127.0.0.1:8765');
  def click(name): page.get_by_role('button',name=name,exact=True).click()
  def login(name):
   page.get_by_label('Benutzername').fill(name);page.get_by_label('Passwort').fill('Demo-Only-123456');click('Anmelden')
  def logout(): click('Abmelden');page.get_by_role('heading',name='Willkommen bei WorkAssist').wait_for()
  login('redaktion');click('Neue Anleitung');page.get_by_label('Anleitungsnummer').fill('AA-TEST');page.get_by_label('Titel',exact=True).fill('Testanleitung');page.get_by_label('Titel des Arbeitsschrittes').fill('Teil bereitstellen');page.get_by_label('Einfaches Deutsch').fill('Hole das Teil.');buf=io.BytesIO();Image.new('RGB',(320,240),(160,185,95)).save(buf,'PNG');page.get_by_label('Datei auswählen').set_input_files({'name':'teil.png','mimeType':'image/png','buffer':buf.getvalue()});page.get_by_label('Name des Mediums').fill('Werkstück');click('Datei hochladen');page.get_by_text('Medium gespeichert.').wait_for();page.get_by_label('Beschreibung / Textalternative').fill('Grünes Werkstück, Mitte markiert');page.get_by_label('Form',exact=True).select_option('circle');click('Markierung setzen');assert page.locator('.marked-image svg circle').count()==1;click('Vorschau');assert page.locator('.marked-image svg circle').count()==1;click('Zurück zum Editor');click('Speichern');page.get_by_text('Entwurf gespeichert.').wait_for();click('Zur Prüfung');page.get_by_text('In Prüfung',exact=True).wait_for();logout()
  login('pruefung');page.get_by_role('row').filter(has_text='Testanleitung').get_by_role('button',name='Öffnen').click();click('Freigeben');page.get_by_text('Freigegeben',exact=True).wait_for();page.get_by_role('row').filter(has_text='Testanleitung').get_by_role('button',name='Öffnen').click();click('Veröffentlichen');page.get_by_role('row').filter(has_text='Testanleitung').get_by_text('Veröffentlicht').wait_for();logout()
  login('arbeit');page.get_by_role('button',name='Testanleitung',exact=False).click();click('Arbeit starten');page.get_by_role('heading',name='Hole das Teil.').wait_for();assert page.locator('.marked-image svg circle').count()==1;page.locator('.marked-image img').evaluate('(img) => img.decode()');click('Erledigt – weiter');page.get_by_role('heading',name='Fertig!').wait_for();click('Neue Aufgabe');page.get_by_role('button',name='Schrauben verpacken',exact=False).click();page.get_by_label('1 Schachtel').check();page.get_by_label('4 Schrauben').check();click('Arbeit starten');page.get_by_role('heading',name='Hole eine Schachtel.').wait_for();click('Pause');click('Weiterarbeiten');click('Erledigt – weiter');page.get_by_role('heading',name='Lege 4 Schrauben hinein.').wait_for();page.screenshot(path=str(root/'test-output')+'/WorkAssist_V06_Player.png');page.set_viewport_size({'width':390,'height':844});page.screenshot(path=str(root/'test-output')+'/WorkAssist_V06_Mobil.png',full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.set_viewport_size({'width':1280,'height':800});logout()
  login('redaktion');page.get_by_role('row').filter(has_text='Schrauben verpacken').get_by_role('button',name='Öffnen').click();click('Neue Revision');page.get_by_role('heading',name='Schritt 1 bearbeiten').wait_for();page.screenshot(path=str(root/'test-output')+'/WorkAssist_V06_Studio.png');logout();login('admin');page.get_by_role('heading',name='Benutzer und Rollen').wait_for();page.screenshot(path=str(root/'test-output')+'/WorkAssist_V06_Admin.png');assert not errors,errors; b.close()
 print('Browser smoke test passed.')
finally:
 p.terminate();p.wait(timeout=10)
