# WorkAssist V0.8.1 – Fehlerkorrektur

**Keine Produktionsfreigabe.** Eigenentwicklung für inklusive Arbeitsassistenz. V0.8 baut unmittelbar auf dem stabilisierten V0.7.1-Kern auf. Brändi-Farbwelt, Benutzerführung, REST-API, Datenschutz, Freigaben und Docker-first/OpenShift-ready-Zielsetzung bleiben erhalten. Der bisherige FastAPI-/SQLAlchemy-/JavaScript-Stack bleibt aus Kompatibilitätsgründen vorerst bestehen.

## Fehlerkorrektur V0.8.1 (R01–R04)

- Fehlende, unvollständige (Längenabweichung) oder falsch zugeordnete Medien sperren die Anleitung im Player, in der Liste, beim Direktzugriff, beim Medienabruf und beim Export. Die bestehende Statusprüfung stoppt laufende Aufgaben bei `invalid`. Keine neuen personenbezogenen Durchführungsdaten. Die Prüfung ist keine kryptografische Integritätsprüfung: gleich lange beschädigte Dateien sind damit nicht vollständig erkennbar. Vollständiger Restore-/Medien-Hash-Test bleibt offen.
- Pflichtinhalte müssen sichtbare Zeichen enthalten. Unicode-NFC für Pflichttexte; unsichtbare Formatzeichen, alleinstehende kombinierende Zeichen und definierte Blank-Zeichen zählen nicht als sichtbarer Inhalt. Gültige Sonderzeichen bleiben erhalten. Historische Daten werden nicht umgeschrieben. Ungültige Veröffentlichungen sind bis zur fachlichen Korrektur nicht nutzbar.
- PDF verwendet DejaVu Sans Regular/Bold aus dem lokalen OS-Paket `fonts-dejavu-core` (Dockerfile installiert dieses beim Build). Die verwendeten Schriften werden im PDF eingebettet. Ohne Docker lokal z.B. unter Debian/Ubuntu `sudo apt-get install fonts-dejavu-core`; optional `WORKASSIST_PDF_FONT_DIR` für einen anderen lokalen Pfad. Nicht darstellbare Zeichen führen zu HTTP 422 mit Unicode-Codepunkt; fehlende Schrift zu HTTP 503. Keine externe Schriftabfrage zur Laufzeit. ZIP/QR bleiben unabhängig von der PDF-Zeichenabdeckung.
- A5-Arbeitsplatzetikett: festes Querformat, Titel-Zeilenumbrüche als Leerzeichen, automatische Schriftgrössenanpassung (20–12 pt), nötigenfalls ausdrücklich als gekürzt gekennzeichneter Titel. Anleitungsnummer und QR bleiben sichtbar. Feste QR-Grösse 128 pt inklusive weisser Ruhezone. Keine neue Seite durch lange Titel.

### Upgrade V0.8.0 → V0.8.1

Keine neue Tabelle, keine Schemaänderung und keine Datenmigration erforderlich. V0.8 unverändert sichern, Datenbank sichern und Restore vorab prüfen. ZIP separat entpacken, bisherige `.env` übernehmen, **bisherigen Compose-Projektnamen** bzw. das bisherige Datenbank-Volume beibehalten. Zuerst auf einer Staging-Kopie `docker compose -p <bisheriges-projekt> up -d --build` ausführen (Platzhalter ersetzen). Publikation, Medien, PDF, QR und Anmeldung prüfen. Keine produktiven Freigaben. Falls Altanleitungen nun gesperrt werden, fachlich prüfen und über eine neue Revision korrigieren; die Originaldaten bleiben erhalten. Zurückrollen nur mit Berücksichtigung der Sicherheitsfehler der V0.8.

Zusätzliche Tests: `python -m pytest -q` (inkl. `test_review_v08.py`, `test_v081.py`), `node --test tests/*.test.cjs`, `python tests/upgrade_v08.py /pfad/zur/entpackten/workassist-v08`. Testfallkatalog: `docs/Testfallkatalog-V08.md`. Docker/PostgreSQL, echter Browser, Restore, OpenShift und vollständige Barrierefreiheitsprüfung bleiben ausstehend.

## Bisherige Funktionen aus V0.8

- Studio → veröffentlichte oder historische Revision öffnen → **Export und Arbeitsplatz**. PDF (vollständig oder visuell), Sprache auswählen. Aktuell veröffentlichte Revisionen bieten ausserdem QR-PNG und druckbares A5-Arbeitsplatzetikett (Erkennungsbild aus dem ersten Schritt, sofern vorhanden). Historische PDFs sind auf jeder Seite als nicht zur Ausführung gekennzeichnet. Ein heruntergeladener Ausdruck kann nicht automatisch zurückgezogen werden; Gültigkeit immer digital prüfen. In diesem Stand werden nicht alle Demo-SVGs gedruckt; echte hochgeladene Bilder und Markierungen erscheinen im PDF. Videos und Audio werden mit ihrer Beschreibung referenziert, nicht eingebettet. PDF ist textbasiert, nicht als PDF/UA zertifiziert.
- QR-Codes verweisen auf `PUBLIC_BASE_URL/#anleitung=<stabile Anleitungs-ID>`, nicht auf Revisionen oder Zugangsdaten. Nach Anmeldung oder mit registriertem Arbeitsplatz wird die aktuelle, erlaubte Version geladen. Rückzug und fehlende Berechtigung werden serverseitig abgewiesen. Der Code ist kein Berechtigungsnachweis. Player: QR-Code öffnen; eingebaute Kameraerkennung nur bei Browserunterstützung der BarcodeDetector-API und sicherem Kontext. Alternativ Kamera-App des Geräts oder Link einfügen. Kamera nur auf ausdrückliche Aktion, keine Speicherung/Übertragung der Frames. Physische Geräte- und Kameratests offen.
- Datenpaket: JSON mit Schema-ID, Revisionsstand, Sprachvarianten, Materialliste, Medien und Bildmarkierungen sowie SHA-256-Prüfsumme pro Mediendatei. Keine Konten, Passwörter, Sitzungen oder Ausführungsdaten. ZIP ist ein Datenexport, kein Importformat und kein vollständiges Backup. Inhalt kann personenbezogene Fotos/Audio enthalten und muss entsprechend geschützt werden.
- Material- und Werkzeugstamm pro Arbeitsgruppe, mit Bezeichnung, Typ, Einheit, interner Nummer und Aktivstatus. In Studio bearbeiten; beim Erstellen einer Anleitung Eintrag und optionale Menge in die Materialliste übernehmen. Der Text wird als Momentaufnahme gespeichert. Änderungen am Stamm ändern keine vorhandene Revision. Keine Lagerverwaltung und keine Bestandsbuchungen.
- Neue Funktionsmodule `app/export_routes.py`, `app/export_documents.py`, `app/resource_catalog.py`, `app/static/exports.js`, `app/static/resources.js`. Bestehender Kern nicht grundlegend umgeschrieben. Additive Tabelle `resource_catalog`; alle alten Tabellen/Spalten unverändert. PDF und ZIP sind auf zwei gleichzeitige Generierungen pro App-Prozess begrenzt; PDF maximal 120 Bildreferenzen und 96 MiB eindeutige Bilddaten, ZIP maximal 128 MiB Mediendaten. ZIP wird in temporäre Datei geschrieben. Limits sind vorläufig, keine globalen Speicherquoten.

## Installation (isolierter Linux-Testserver)

```sh
cd workassist-v081
cp .env.example .env
# .env bearbeiten: eigene zufällige Passwörter setzen; für isolierten Test ggf. DEMO_DATA=1
# PUBLIC_BASE_URL auf die tatsächlich erreichbare Adresse setzen

docker compose up -d --build
docker compose ps
```

Lokal: `http://localhost:8080`. Compose bindet absichtlich an `127.0.0.1`. Für Tablets ist eine echte, von ihnen erreichbare HTTPS-Adresse über einen vertrauenswürdig konfigurierten Reverse Proxy und `COOKIE_SECURE=1` erforderlich. **Nicht** einfach Port 8080 im Netzwerk freigeben. `PUBLIC_BASE_URL` muss diese dauerhafte URL (Schema + Host, optional Port, ohne Pfad/Parameter) enthalten. Für rein lokale Tests ist `http://localhost:8080` zulässig, aber QR-Codes damit funktionieren nicht auf anderen Geräten. Host-Header werden nicht zur QR-Erstellung verwendet. Bei späterem Wechsel von Docker zu OpenShift denselben DNS-Namen erhalten, damit gedruckte QR-Codes gültig bleiben.

## Upgrade V0.7.1 → V0.8

1. Vorhandene `.env`, Compose-Projektnamen und Datenbank sichern. Wiederherstellung vorab in einer isolierten PostgreSQL-Instanz prüfen. Vorhandene Volumes nicht löschen (`down -v` vermeiden).
2. ZIP in neues Projektverzeichnis entpacken. Bestehende sichere Konfiguration übernehmen und `PUBLIC_BASE_URL` ergänzen. In Staging eine Kopie der Datenbank nutzen. Erster Start mit nur einer App-Instanz: die neue Stammdatentabelle wird additiv erzeugt; keine Umwandlung bestehender Inhalte.
3. Mit dem bisherigen Compose-Projektnamen arbeiten, damit das richtige Datenbank-Volume verwendet wird. Start, Gesundheitsprüfung, Freigabeablauf, Export, QR-Zugriff und Stammdaten praktisch testen. Keine produktive Freigabe ohne Betriebs-/Sicherheits-/Barrierefreiheitsprüfung.
4. Bei Rückfall vorheriges Paket und Sicherung in separater Umgebung prüfen. Änderungen seit der Sicherung berücksichtigen. V0.7.1-Archiv ist unverändert.

## Tests

```sh
python -m pip install -r requirements.txt -r requirements-dev.txt
python -m pytest -q
node --test tests/*.test.cjs
python tests/upgrade_v071.py /pfad/zur/entpackten/workassist-v071
# Optional: Browser installieren (Playwright Chromium oder CHROMIUM_PATH setzen)
python tests/browser_smoke.py
python tests/browser_v08.py
```

Automatisierte Tests erzwingen temporäre SQLite-Testdatenbanken. Die Browser-Skripte starten eigene lokale Server mit fiktiven Daten; sie dürfen nicht gegen Produktionsdaten umgebogen werden. Ergebnisse und Grenzen siehe `Testprotokoll.md` und `Review-Status.md`.

## Verbleibende Konsolidierung vor Pilotfreigabe

Die vollständigen Arbeitspakete V0.7.2 (Architektur/Migrationsframework/Objektspeicher) und V0.7.3 (technische Validierung) sind **nicht abgeschlossen**. Der vorliegende funktionale Stand ist V0.8, keine betriebliche Freigabe. Offen sind insbesondere: vollständige Modularisierung und Typisierung, Alembic, Fremdschlüssel-Retrofit, externe Medienablage, TLS/MFA/Passwortmanagement, Upload-/Speicherquoten und Malwareprüfung, vollständiger Browser-, Docker-/PostgreSQL-, Backup-/Restore-, Last-, Sicherheits- und WCAG-Test sowie Erprobung mit der Zielgruppe. Kein Helm Chart, keine bestätigte OpenShift-Kompatibilität. Keine personenbezogene Fortschrittsprotokollierung eingeführt.

---

## Historische V0.7.1-Dokumentation

Nachfolgende historische Anleitungen dienen als Hintergrund. Bei abweichenden Versionsangaben, Upgrade- oder Testbefehlen gilt der obige V0.8-Abschnitt. Insbesondere bleibt die kontinuierliche Player-Statusprüfung aus V0.7.1 aktiv.

# WorkAssist V0.7.1 – Stabilisierung und Regressionstests

## V0.7.1: Konsolidierung nach Review

Diese Entwicklungsversion behebt F01/F02/F03, begrenzt Anmeldeversuche und stärkt Sitzungs- sowie Transaktionsschutz. Das Brändi-Design und bestehende Fachfunktionen bleiben erhalten. **Keine Produktionsfreigabe.** Siehe `Review-Status.md` und `Testprotokoll.md` für genaue Ergebnisse und offene Punkte.

### Upgrade von V0.7 (nur Test/Staging)

1. Bestehenden Compose-Projektnamen und `.env` notieren; Datenbank und Konfiguration sicher sichern. Keine Volumes löschen. Die neue Sicherungsanleitung steht unten.
2. Zuerst mit einer isolierten Kopie der Datenbank und einem anderen Testprojekt prüfen. Beim ersten Start nur eine App-Instanz betreiben. V0.7.1 fügt `auth_attempts` additiv hinzu; bestehende Daten werden nicht umgeschrieben. Ungültige Altveröffentlichungen werden im Player ausgeblendet, bleiben aber im Studio vorhanden. Altdaten mit leerer/Platzhalter-Anleitungsnummer brauchen einen separat abgestimmten Korrekturprozess; keine manuellen Änderungen in der Produktiv-DB ohne Sicherung und Prüfung.
3. Nach erfolgreicher Prüfung mit bisherigem Projektnamen und gesicherter Konfiguration starten: `docker compose -p <bisheriger-projektname> up -d --build`. Den Platzhalter ersetzen. `docker compose -p <bisheriger-projektname> ps` und `/health/ready` prüfen. Keine Migration auf OpenShift in diesem Schritt.
4. Rückfall: App stoppen, vorheriges ZIP und vorherige Datenbanksicherung in **separater** Umgebung wiederherstellen und prüfen. V0.7 enthält die dokumentierten Sicherheitsfehler und darf nicht als Produktivlösung eingesetzt werden.

### Backup und Wiederherstellung (PostgreSQL, mit dem bestehenden Compose-Projekt)

Die neuen Shell-Skripte sind noch nicht gegen PostgreSQL ausgeführt worden. Zuerst in Staging testen. Zielverzeichnis ausserhalb der App erstellen, nur berechtigte Personen erhalten Zugriff. Bei abweichendem Compose-Projektnamen zuerst `export COMPOSE_PROJECT_NAME=<bisheriger-projektname>` setzen. Datenbankdump enthält auch die Medien und Sitzungshashes; vertraulich behandeln, verschlüsselt/offsite sichern. `.env` getrennt und verschlüsselt sichern.

```sh
mkdir -p /sicherer/pfad
sh deployment/backup.sh /sicherer/pfad/workassist-$(date +%Y%m%d-%H%M%S).dump
sh deployment/restore-check.sh /sicherer/pfad/<tatsaechlicher-dateiname>.dump
```

Das Restore-Skript legt eine neue temporäre Datenbank an, prüft die Wiederherstellung und Publikationsverweise und löscht nur die von ihm selbst angelegte Testdatenbank. Es überschreibt die Live-Datenbank nicht. Auf einem Staging-Server mit ausreichend Platz ausführen; der DB-Benutzer braucht CREATEDB-Rechte. Der Test ersetzt keine vollständige Disaster-Recovery-Übung inklusive Applikationsstart, Medien, Konfiguration und Anmeldungen. Für einen echten Restore eine neue isolierte PostgreSQL-Instanz mit leerer Datenbank bereitstellen und den Dump mit `pg_restore --exit-on-error --no-owner --no-privileges` in diese einspielen; danach App mit neuer DB-Verbindung testen, erst dann kontrolliert umschalten. Sicherungsplan und Aufbewahrung organisational festlegen. Kein `down -v`.

### Sicherheitsverhalten

- Player prüft die aktuelle Revision beim Öffnen, vor kritischen Aktionen, im sichtbaren Browser regelmässig (5 s Intervall, 5 s Anfrage-Timeout) sowie beim Wiederwechsel in den Tab. Bei Rückzug, normalem Versionswechsel, Zugriffsentzug oder Netzfehler wird die Anleitung blockiert. Auch normale Versionswechsel unterbrechen derzeit bewusst den laufenden Vorgang. Der Browser kann Timer im Hintergrund drosseln; keine garantierte Echtzeit-Abschaltung und kein Ersatz für Maschinensicherheit.
- Bei Wechsel von Konto oder Gerät wird das bisherige Browser-Sitzungstoken widerrufen. Abgelaufene Sitzungen werden bei erfolgreichen Anmeldungen bereinigt. Fortschritt verbleibt im Browser-Arbeitsspeicher; keine neue Durchführungsprotokollierung.
- Anmeldebegrenzung: 10 Versuche pro normalisiertem Kontonamen, 120 pro vom Server erkanntem Ursprung, 30 Geräteregistrierungen pro Ursprung, jeweils pro festem Fünf-Minuten-Zeitfenster. Auch unbekannte Konten durchlaufen das Passwort-Hashing. Zähler sind DB-basiert; pseudonymisierte Hashes, keine Klartext-Anmeldedaten. Hinter Reverse Proxy können viele Geräte denselben Ursprung teilen; vor breiter Einführung Limits und vertrauenswürdige Proxy-Konfiguration prüfen. Zeitfenster sind nicht gleitend; gezielte Kontosperrung durch Dritte bleibt möglich.
- Lokaler Testbetrieb bleibt an 127.0.0.1 gebunden. Für Netzwerkbetrieb zwingend TLS mit vertrauenswürdigem Zertifikat über einen vorhandenen, korrekt konfigurierten Reverse Proxy, `COOKIE_SECURE=1` und keine direkte App-Portfreigabe. HSTS wird bei dieser Einstellung ausgeliefert. MFA, Recovery, Virenscanner und Quoten sind noch offen.

### Wiederholbare Tests

```sh
python -m pytest -q
node --test tests/player_status.test.cjs
python tests/upgrade_v07.py /pfad/zur/entpackten/workassist-v07
```

Die API-Tests erzwingen eine isolierte temporäre SQLite-Datenbank; keine bestehenden Zugangsdaten verwenden. Die Node-Tests prüfen die tatsächliche Player-Logik mit DOM-/Fetch-Stubs, nicht die gerenderte Oberfläche. Die vorhandenen Browser-Skripte sind weiterhin mitgeliefert. Docker, PostgreSQL, Backup/Restore-Skripte und vollständiger Browser-/WCAG-Test sind vor einer Pilotfreigabe noch praktisch zu validieren.

---

## Bisherige Funktionen und historische Hinweise aus V0.7


**Entwicklungsstand, keine Produktionsfreigabe.** Für isolierte Testumgebungen mit fiktiven Daten. Eigenentwicklung für inklusive digitale Arbeitsanleitungen, basierend auf den Brändi-GUI-Prototypen V0.4. Die Farbwerte sind eine Annäherung an das Corporate Design.

## Inhalt dieser Version

- Ein gemeinsames Web-Frontend für Player, Redaktion, Freigabe und Administration, mit gemeinsamem CSS und Illustrationen aus dem Player-Prototyp.
- Echte REST-API, persistente SQL-Datenbank, serverseitige Rollen, passwortbasierte Anmeldung mit Sessions, administrative Audit-Ereignisse.
- Arbeitsanleitungen erstellen, Schritte hinzufügen, sortieren, duplizieren, entfernen, Deutsch/einfaches Deutsch, Material-/Werkzeugliste, Beispielillustrationen, Vorschau.
- Entwurf → Prüfung → Freigabe → Veröffentlichung; unterschiedliche Konten/Rollen für Erstellung und Freigabe; neue Revisionen ändern alte veröffentlichte Inhalte nicht; Rückzug.
- Player zeigt nur veröffentlichte Anleitungen; Materialcheckliste, Schrittführung, Bestätigung, Pause/Hilfe, Vorlesen (browserabhängig), Schriftgrösse. Fortschritt bleibt nur in der laufenden Browseransicht; kein dauerhaftes personenbezogenes Ausführungsprotokoll. Bei Fortsetzung und Weitergehen wird der aktuelle Veröffentlichungsstand geprüft, bei Versionswechsel wird abgebrochen.
- Benutzer erstellen, deaktivieren und aktivieren; Rollenzuweisung bei Erstellung; Spracheinstellung.

## Neu in V0.6

- Zentrale Medienbibliothek mit Suche, Upload und Wiederverwendung. Bis zu vier Medien je Schritt, Beschreibung/Textalternative, Bild-, Audio- und Videoanzeige im Player sowie Vorschau.
- Fotoaufnahme über das mobile Datei-/Kamerafeld (gerätabhängig); Sprachaufnahme über MediaRecorder (HTTPS oder localhost, Browserfreigabe erforderlich, max. 2 Minuten). Alternativ Audiodatei hochladen. Lokale deutsche Browserstimme für Vorlesen, sofern verfügbar; kein Cloud-TTS.
- Pfeile, Kreise und Nummern über Bildposition oder numerische Koordinaten setzen und entfernen. Markierungen werden pro Revision gespeichert. Keine Änderung der Mediendatei durch Markierungen. Einfache Textformatierung (Fett und Aufzählungszeichen) in Standarddeutsch; kein vollständiger WYSIWYG-Editor.
- Serverseitiger Uploadschutz: max. 8 MiB für Bilder, 32 MiB für Audio/Video; JPEG/PNG/WebP werden geprüft und als JPEG mit maximal 2400 Pixel Kantenlänge und ohne EXIF-Metadaten gespeichert. Originaldateien werden nicht separat archiviert. Audio/Video werden mittels ffprobe auf Container-/Streamtyp geprüft, aber nicht transkodiert oder auf Schadsoftware gescannt. Browserkompatibilität hängt vom Codec ab. Untertitel noch nicht implementiert; Beschreibung/Transkript manuell ergänzen. Nur geeignete, fiktive Testmedien verwenden.
- Medien sind unveränderlich, in einer neuen Tabelle `media_assets` in derselben SQL-Datenbank gespeichert. Redaktion und QM lesen die Bibliothek; nur Redaktion lädt hoch. Mitarbeitende erhalten Medien nur mit einer aktuell veröffentlichten Version, die das Medium referenziert. Kein Medienlösch- oder Ersetz-Endpunkt. Nicht verwendete Uploads bleiben erhalten. Das ist ein bewusst einfacher Zwischenschritt; bei grossen Medienmengen sind Speicherbedarf, Limits, Backup und S3-kompatible lokale Ablage zu evaluieren.

## Neu in V0.7

- Standorte, Abteilungen (Bezeichnungen innerhalb eines Standorts) und Arbeitsgruppen. Benutzer können mehreren Gruppen zugeordnet werden. Anleitungen und Medien gehören in diesem Entwicklungsstand jeweils genau einer Gruppe; die Zuordnung erfolgt beim Erstellen. Redaktion/QM sehen nur ihre Gruppen; die Medienbibliothek ist ebenfalls gruppenbeschränkt. Mitarbeitende sehen ausschliesslich aktuell veröffentlichte Inhalte ihrer Gruppen. Technische Admins erhalten keinen automatischen fachlichen Zugriff.
- Administration: Standorte und Gruppen erstellen; Konten Gruppen und Assistenzprofilen zuordnen; Profile erstellen/bearbeiten; Arbeitsplätze erstellen, umgruppieren, deaktivieren und neu registrieren.
- Registrierter Arbeitsplatz: einmaliger zufälliger Registrierungscode (192 Bit, 10 Minuten gültig, Hash in DB). Auf dem Tablet wird der Code im Anmeldebildschirm eingegeben; danach besteht eine serverseitige widerrufbare Gerätesitzung von höchstens 30 Tagen. Kein persönliches Mitarbeiterkonto erforderlich; intern besitzt das Gerät ein technisches Konto mit ausschliesslicher Player-Rolle. Neuer Code, Deaktivierung oder Trennen des Arbeitsplatzes widerruft die Sitzung. Keine Codes per URL oder in Audit-Ereignissen. Nur isoliert bzw. mit TLS testen; keine unverschlüsselten Gerätezugänge im Produktivnetz. Physische Gerätesicherung erforderlich.
- Assistenzprofile: Deutsch/einfaches Deutsch, drei Schriftgrössen, geführter Modus, sequenzielle Checkliste, kompakte Übersicht, Vorlesen ein/aus. Profil an Konto oder Gerät zuweisen. Lokale Änderungen im Player gelten nur für die laufende Seite/Sitzung; keine personenbezogenen Leistungsdaten. Profiländerungen werden bei erneuter Anmeldung oder Neuladen wirksam.
- Je Anleitung `session` (Abhaken in der laufenden Browseransicht, Pause/Fortsetzen ohne Reload) oder `view` (Nur anzeigen). Sicherheitshinweise und Kontrollschritte sind im Nur-Anzeigen-Modus nicht zulässig; bei solchen Anleitungen wird immer die geführte Ansicht genutzt. Die kompakte Ansicht einfacher Aufgaben ist eine Übersicht vor dem normalen geführten Ablauf. Bestätigungen sind keine nachgewiesene Qualitätsprüfung; sie werden nicht serverseitig gespeichert.
- Keine Diagnosen, keine Leistungserfassung, keine Fortschrittsdatenbank. Fortschritt geht beim Neuladen, Abmelden oder Verlassen der Aufgabe verloren. Wie in V0.6 wird der Veröffentlichungsstand bei Beginn/Fortsetzung und Weitergehen geprüft; keine kontinuierliche Widerrufsbenachrichtigung im offenen Player. Bereits heruntergeladene Inhalte lassen sich nicht technisch zurückholen.

## Upgrade von V0.6

Vor dem Upgrade die Datenbank und `.env` sichern, Wiederherstellung testen und eine Kopie als Staging verwenden. Den bisherigen Compose-Projektnamen und das PostgreSQL-Volume beibehalten. Beispiel: neue Dateien in bisherigem Projektverzeichnis bereitstellen, `.env` erhalten; alternativ `docker compose -p <bisheriger-projektname> up -d --build`. Nicht `docker compose down -v` ausführen.

Beim ersten V0.7-Start werden additive Tabellen angelegt und die vorhandenen Nicht-Admin-Konten, Anleitungen und Medien einer gemeinsamen **Bestandsgruppe** zugeordnet. Damit bleibt der bisherige Zugriff zunächst erhalten. Vor Nutzung die Bestandsgruppe fachlich überprüfen; bei neu angelegten Konten müssen Gruppen ausdrücklich zugeordnet werden. Bestehende Anleitungen bleiben in der Bestandsgruppe, eine gruppenübergreifende Freigabe oder Übertragung ist noch nicht implementiert. Nur eine App-Instanz beim ersten Start. Upgrade mit echter V0.6-SQLite-Datenbank und wiederholtem Initialisieren getestet; PostgreSQL-Upgrade und Rollback nicht praktisch geprüft. Für Rückkehr zu V0.6 das vorherige Backup verwenden (V0.6 kennt keine Gruppentrennung). Keine automatische Migration der Mockup-Daten.

## Installation Phase 1 – Docker Compose

Voraussetzung: Docker Engine und Docker Compose v2 auf Linux, Internetzugriff zum initialen Image-Build oder eigener Paket-/Image-Mirror. Nach dem Build keine zwingenden externen Dienste für die Kernfunktion. Der Entwicklungsserver bindet ausschliesslich an Loopback; **nicht öffentlich freigeben**.

```sh
cp .env.example .env
# .env bearbeiten: beide Passwörter durch eigene starke Werte ersetzen.
# DB_PASSWORD nur URL-sichere Zeichen (z.B. openssl rand -hex 24).
# Für eine isolierte Testinstallation mit Beispieldaten DEMO_DATA=1 setzen.
docker compose up -d --build
docker compose ps
docker compose logs -f app
```

Im Browser auf demselben Rechner `http://localhost:8080` öffnen. Für einen entfernten Testserver via SSH-Tunnel:

```sh
ssh -L 8080:127.0.0.1:8080 BENUTZER@SERVER
```

Dann auf dem eigenen Rechner `http://localhost:8080` öffnen. Die DB wird beim ersten Start eingerichtet. Der Bootstrap-Benutzer heisst `admin`; Passwort ist der eigene Wert von `BOOTSTRAP_PASSWORD`. Bei `DEMO_DATA=1` werden nur bei erstmaliger DB-Initialisierung zusätzlich `redaktion`, `pruefung`, `arbeit` mit demselben Bootstrap-Passwort und eine Beispielanleitung angelegt. **Nur für isolierte Demo verwenden.** Ohne Demo legt die Administration die separaten Konten und Arbeitsgruppen an; mindestens eine gemeinsame Gruppe für Redaktion, Prüfung und Mitarbeitende zuweisen. Das Ändern der .env ändert keine existierenden Passwörter. Passwortänderung und MFA sind noch nicht implementiert.

```sh
# Beenden, Daten bleiben erhalten
docker compose down
# WARNUNG: docker compose down -v löscht die Datenbank unwiderruflich.
```

## Lokaler Entwicklungsstart (ohne Docker)

Python 3.13; eigene virtuelle Umgebung empfohlen. SQLite wird standardmässig verwendet, für Entwicklung und Tests.

```sh
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
export BOOTSTRAP_PASSWORD='Eigenes-langes-Testpasswort'
export DEMO_DATA=1
python -m uvicorn app.main:app --host 127.0.0.1 --port 8080
```

## Testablauf V0.7

1. Als Admin unter Organisation einen Standort und zwei Gruppen anlegen. Unter Benutzer und Rollen Redaktion, QM und Mitarbeitende einer Gruppe zuweisen (bei Demo für die bestehende Beispielanleitung zunächst die Bestandsgruppe verwenden).
2. Unter Assistenzprofile ein Profil erstellen und einem Mitarbeitenden zuweisen. Unter Arbeitsplätze ein Gerät erstellen, dieselbe Gruppe und das Profil wählen. Registrierungscode kopieren.
3. In einem zweiten Browserprofil oder privaten Fenster die App öffnen und den Code unter „Gemeinsamer Arbeitsplatz“ eingeben. Das Gerät darf nur veröffentlichte Anleitungen seiner Gruppe sehen. Code ein zweites Mal verwenden: muss scheitern.
4. Admin ändert die Gruppe des Geräts: beim nächsten Abruf dürfen die alten Anleitungen nicht mehr verfügbar sein. Gerät deaktivieren: weitere API-Zugriffe müssen mit 401 scheitern.
5. Redaktion erstellt eine einfache Anleitung mit „Nur anzeigen“ und eine mit „Abhaken – nur laufende Sitzung“. QM gibt beide frei. Player vergleicht die Modi und die Darstellung mit dem zugewiesenen Profil. Kontrolle/Sicherheit im Nur-Anzeigen-Modus muss bei Speicherung abgelehnt werden.

## Bisheriger durchgehender Testablauf

1. Als Redaktion eine Anleitung mit Nummer, Titel, Arbeitsbereich, Materialliste und Schritten erstellen. Speichern, Vorschau, zur Prüfung.
2. Abmelden, als Prüfung anmelden, Anleitung öffnen, freigeben und veröffentlichen.
3. Als Mitarbeitende anmelden, Anleitung auswählen, Materialien abhaken, starten, Schritte bestätigen.
4. Als Redaktion neue Revision erstellen. Alte Veröffentlichung bleibt sichtbar, bis neue Revision freigegeben und veröffentlicht ist.
5. Als Prüfung Anleitung zurückziehen. Sie darf im Player nicht mehr aufrufbar sein.

## Tests

```sh
pip install pytest httpx
python -m pytest -q
node --check app/static/app.js
node --check app/static/media.js
node --check app/static/org.js
# optional: Browser-Test
pip install playwright
python -m playwright install chromium
python tests/browser_smoke.py
python tests/browser_media.py
```

Die API-Integrationstests verwenden eine temporäre SQLite-Datenbank und überprüft Authentifizierung, Zugriffskontrolle, Entwurf, Revision, Freigabe, Rückzug, Benutzerdeaktivierung und Schutz vor konkurrierendem Überschreiben. In der Erstellungsumgebung wurden fünf Tests erfolgreich ausgeführt (Core, Medien-Lebenszyklus, Audio, Video, Organisation/Geräte). Zusätzlich SQLite-Upgrade V0.6 → V0.7 geprüft. JS-Syntaxprüfung erfolgreich. Chromium blockierte localhost mit ERR_BLOCKED_BY_ADMINISTRATOR; die Browser-Tests liegen bei, die GUI-Medienabläufe, Kamera und Mikrofon wurden nicht praktisch bestätigt. Docker, PostgreSQL und OpenShift wurden hier nicht ausgeführt. `GET /openapi.json` liefert die Schnittstellenbeschreibung. Die interaktive Swagger-Oberfläche ist wegen der strengen CSP und CDN-Abhängigkeit nicht als Offline-Feature vorgesehen.

## Architekturentscheidung und Grenzen

V0.7 setzt V0.6 fort und verwendet **FastAPI + SQLAlchemy** und ein gemeinsames, frameworkfreies JavaScript/CSS-Frontend. Django, DRF und aktuelle React/TypeScript-Abhängigkeiten konnten in der Erstellungsumgebung nicht installiert werden (Netzwerk/DNS). Dies ist ein testbarer Zwischenschritt, keine endgültige Entscheidung gegen Django/React. Keine automatische Migration der V0.4-Mockup-Daten. Die V0.4-Mockups sind als Designreferenz in `docs/gui-v04.zip` enthalten.

Die Datenbankstruktur ist ein Entwicklungsmodell, kein revisionssicheres DMS. Additive Initialisierung, kein umfassendes Migrationsframework; keine verifizierte Skalierung. Es fehlen insbesondere Mehrfachzuordnung einzelner Anleitungen/Medien zu Gruppen, Standort-/Gruppenbearbeitung und -löschung, gruppenweite Standardprofile, Änderung der Rolle bestehender Konten, persönliche PIN/QR-Ausweise (erst nach Rate Limits, sicheren Credential- und Recovery-Verfahren), SSO/MFA, Passwortwechsel, PDF und Anleitungs-QR, vollständiger Rich-Text-Editor, Untertitel, Medienlöschung und Schadsoftwareprüfung, S3-Speicher, Backup/Restore, Last-/Sicherheitstests, WCAG- und Zielgruppentests. Gerätecookies sind wie andere Zugangsdaten zu schützen; keine MDM-Integration. Keine Produktivfreigabe. Vorlesen setzt eine vom Browser als lokal gemeldete deutsche Stimme voraus. Kein sicherer Einsatz an realen Arbeitsplätzen vor Prüfung und Freigabe durch die Organisation.

## Phase 2 – OpenShift

Das App-Image verwendet Port 8080, einen Nicht-Root-Benutzer und gruppenbeschreibbare Verzeichnisse für variable UIDs; externe Datenbank, Konfiguration über Umgebungsvariablen, Health-Endpunkte. Dies ist eine Vorbereitung, keine bestätigte OpenShift-Kompatibilität. Siehe `deployment/openshift.md`. Ein Helm-Chart, TLS/Route, Secrets, DB-Operator, PVC, Backup und Tests unter restricted SCC folgen erst nach stabiler Docker-Phase.

## Lizenz

Eigene Projektlizenz noch nicht festgelegt; keine implizite Veröffentlichung. Abhängigkeiten unter ihren jeweiligen Lizenzen.
