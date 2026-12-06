# WorkAssist V0.7 – Testprotokoll

## Tatsächlich ausgeführt
- `python -m pytest -q tests/test_core.py tests/test_media.py tests/test_organization.py`: 5 bestanden (SQLite, temporäre Test-DB).
- Core und Medien: bisherige Entwurfs-/Freigabe-/Versions-/Rückzugstests, Bildmarkierungen, Uploadschutz, Audio/Video, Zugriff auf veröffentlichte Medien.
- Organisation: zwei getrennte Gruppen, mehrere Gruppen pro Benutzer, explizite Gruppenauswahl für Redaktion, fremde Versionen und Dateien nicht erreichbar; ungültige Gruppenzuordnung abgelehnt; kein Nur-Anzeigen für Sicherheitsschritte; Profilzuordnung; einmalige Gerätecodes; abgelaufene Codes; Umgruppierung, Deaktivierung, neuer Code widerrufen Zugriff; keine Codes im Organisations-GET; Entzug der Benutzergruppe.
- SQLite-Upgrade: tatsächliche V0.6 aus dem bisherigen ZIP mit Beispieldaten initialisiert; anschliessend V0.7 zweimal initialisiert. Eine Bestandsgruppe, drei Benutzerzuordnungen, eine Anleitung mit erhaltener Veröffentlichung. Keine Duplikate. Kein PostgreSQL-Test.
- `node --check app/static/app.js`, `org.js`, `media.js`: bestanden. Syntaxprüfung ist kein GUI-Test.

## Offen / blockiert
- Chromium-Smoke-Test: Start des lokalen Servers erfolgreich; `page.goto` endet mit `net::ERR_BLOCKED_BY_ADMINISTRATOR`. Keine End-to-End-Browserprüfung, keine bestätigte Kamera-/Mikrofonnutzung, keine überprüfte mobile Geräteanmeldung.
- Docker Engine in der Umgebung nicht verfügbar; Docker Compose, PostgreSQL, OpenShift, Lasttest, WCAG und Tests mit Zielgruppe ausstehend. Keine Produktivfreigabe.
- Anleitung für praktische V0.7-Prüfung im README; bestehende Browser-Skripte bleiben als Testgrundlage enthalten.
