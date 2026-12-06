# WorkAssist V0.8 – Testfallkatalog
05.12.2026 | Ausführung nur mit synthetischen Daten in isolierten Testumgebungen.

## Testorganisation
P0 = Freigabeblocker; P1 = vor breiter Einführung; P2 = ergänzende Prüfung. Status: bestanden / fehlgeschlagen / offen / blockiert. Die Baseline umfasst 16 Python- und 8 JS-Testfunktionen. Die 12 neuen automatisierten Fälle sind einzeln unten zugeordnet; weitere Zeilen sind noch auszuführende Abnahmeszenarien und nicht in den 36 automatisierten Fällen enthalten. Ein Test ist erst nach Prüfung des Sollverhaltens und Aufzeichnung des Nachweises bestanden.

### Gemeinsame Testdaten
Zwei Standorte, Gruppen A/B, je zwei Mitarbeitendenkonten, je eine Redaktion und eine unabhängige QM-Person, Admin, gemeinsames Tablet, je Gruppe eine veröffentlichte und eine nicht veröffentlichte Anleitung, Testfoto, Audio, Video, Materialeinträge. Keine tatsächlichen Personen- oder Produktionsdaten. Für Arbeitssicherheit nur ungefährliche Demonstrationsaufgaben.

## A. Neue automatisierte Regressionstests
Datei: `tests/test_review_v08.py`. Kommando: `python -m pytest -q tests/test_review_v08.py`.

| ID | Prio | Schritte | Soll | Ist V0.8 |
|---|---|---|---|---|
| R08-01 | P1 | Anleitung mit 200 W erstellen, veröffentlichen, A5-PDF exportieren. | Genau 1 Seite. | Fehlgeschlagen: 2 |
| R08-02 | P1 | 99-mal A+Zeilenumbruch und B als Titel veröffentlichen, A5 exportieren. | Genau 1 Seite. | Fehlgeschlagen: 10 |
| R08-03 | P0 | ⌀ 4 mm in einfacher Anleitung veröffentlichen, PDF exportieren und extrahieren. | Technisches Zeichen bleibt erhalten. | Fehlgeschlagen: ■ |
| R08-04 | P0 | Unsichtbare U+200B in Titel und einfacher Anweisung, erstellen, einreichen. | Abweisung HTTP 422 spätestens bei Einreichung. | Fehlgeschlagen: 201/200 |
| R08-05 | P0 | Bild veröffentlichen, isoliert Medienzeile entfernen, Player-Gültigkeit und Detail abrufen. | Nicht gültig, Detail gesperrt. | Fehlgeschlagen: current/200 |
| R08-06 | P0 | Anleitung zurückziehen; QR, Etikett, historische PDFs und ZIP abrufen. | QR/Etikett 409; historische PDFs auf jeder Seite markiert; ZIP current=false. | Bestanden |
| R08-07 | P1 | Gleiches Bild in zwei Schritten einer Revision, ZIP exportieren. | Ein Asset und eine Datei, beide Zuordnungen erhalten. | Bestanden |
| R08-08 | P1 | Zwei parallele Anfragen für gleichen Stammdatensatz. | 201 und 409; kein Duplikat. | Bestanden (SQLite) |
| R08-09 | P0 | Mutation mit falschem X-WorkAssist-Header und fremdem Origin. | 403. | Bestanden |
| R08-10 | P0 | Entwurf zweimal mit gleicher Revisionsnummer speichern. | Zweiter Schreibversuch 409; erste Änderung erhalten. | Bestanden |
| R08-11 | P1 | Beide Export-Slots belegen, PDF/ZIP anfordern; Slots freigeben. | 429; danach Export erfolgreich. | Bestanden (ein Prozess) |
| R08-12 | P0 | Redaktionskonto mit Sitzung deaktivieren, QR/PDF/ZIP/Stamm abrufen. | 401 nach Deaktivierung. | Bestanden |

## B. End-to-End und fachliche Abnahme
| ID | Prio | Voraussetzung / Schritte | Erwartetes Ergebnis | Status |
|---|---|---|---|---|
| B01 | P0 | Redaktion erstellt Anleitung inkl. Bild, Material, einfacher Sprache; QM prüft, publiziert; Mitarbeitender öffnet. | Richtige Inhalte und Version, vorher kein Zugriff. | Blockiert: lokaler Chromium-Zugriff |
| B02 | P0 | Anleitung im Player geöffnet; QM zieht in zweitem Browser zurück. | Stoppanzeige, keine nächste Aktion, sichtbarer Hinweis; Polling-Ziel 5 s plus Netzlatenz. | Offen |
| B03 | P0 | Normales Update während Arbeit; danach Wiederaufnahme über QR. | Vorläufiger Stopp bei Versionswechsel; QR öffnet neue Version. | Offen |
| B04 | P0 | Im laufenden Schritt Netzwerk abschalten, nächste Aktion; Verbindung wieder herstellen. | Kein Weitergehen; verständliche Rückkehr, keine unbemerkte Fortschrittsänderung. | Offen |
| B05 | P0 | Arbeitsplatz aktivieren, Anleitung öffnen; Gerät serverseitig widerrufen. | Laufende Arbeit blockiert; erneute Anmeldung erforderlich. | Offen |
| B06 | P0 | Kontroll-/Sicherheitsschritt, Assistenzprofil kompakt/Checkliste auswählen. | Vorgeschriebene Schritte bleiben geführt und nicht überspringbar. | Offen |
| B07 | P1 | Vorbereitung, Häkchen, Pause, Hilfe, zurück, wiederholen; Browser neu laden. | Konsistente Navigation; keine unbemerkte Änderung; Verlust temporären Fortschritts verständlich. | Offen |
| B08 | P1 | Redaktion fotografiert, markiert, nimmt Audio auf; Vorschau, Save, neue Revision. | Medien korrekt, alte Revision unverändert, klare Rückmeldung. | Offen |
| B09 | P1 | Gruppe A Material übernehmen, danach Stammdatum ändern/deaktivieren. | Freigegebene Kopie unverändert; inaktiv nicht neu auswählbar. | Offen |
| B10 | P0 | QR aus Kamera-App scannen ohne Anmeldung; anmelden; falsche Gruppe und zurückgezogene ID testen. | Berechtigte aktuelle Anleitung; sonst verständliche Sperre, kein fremder Zugriff. | Offen |
| B11 | P1 | In-App-Kamera erlauben/verweigern, Dialog per Escape schliessen, erneut öffnen. | Kamera stoppt; Alternative per Link/Gerätekamera. | Offen |
| B12 | P1 | Vollständiges PDF, visuelle Version, A5 und ZIP im Studio herunterladen. | Korrekte Dateien, Sprache, Revision, lesbarer Code, keine Secrets. | Offen |
| B13 | P1 | Zwei Redaktionen bearbeiten denselben Entwurf; eine Autorin verlässt Organisation. | Kein Überschreiben; geregelte Übergabe oder explizit definierter Ersatzprozess. | Offen (Übergabe fehlt) |
| B14 | P0 | QR-Etikett einer alten Revision physisch scannen; alte Papierfassung verwenden wollen. | Aktuelle Revision digital sichtbar; organisatorischer Rückzug alter Ausdrucke. | Offen |

## C. Sicherheit und Datenschutz
| ID | Prio | Voraussetzung / Schritte | Erwartetes Ergebnis | Status |
|---|---|---|---|---|
| S01 | P0 | Jede Rolle gegen alle sensitiven API-Endpunkte; Gruppen A/B, manipulierte IDs. | Deny by default, keine fremden Daten/Medien. | Offen: vollständige Matrix |
| S02 | P0 | TLS-Reverse-Proxy mit interner CA; HTTP und HTTPS testen. | TLS, Secure/HttpOnly/SameSite, keine unsichere Netzübertragung. | Offen |
| S03 | P0 | Passwort falsch, Konto deaktiviert, Session abgelaufen, Gerätecode doppelt/abgelaufen. | Begrenzung und Widerruf greifen, keine Reaktivierung alter Tokens. | Offen im echten Deployment |
| S04 | P1 | 250 synthetische Konten hinter einem Testproxy; legitime Anmeldewelle plus Fehlversuche. | Missbrauch begrenzt ohne organisationsweiten ungewollten Lockout. | Offen |
| S05 | P0 | Upload mit falschem MIME, ungültigen Dateien, Übergrösse, Testsignatur des internen Scanners. | Kontrollierte Ablehnung, Quarantäne, kein Zugriff; keine realen Schadprogramme. | Offen: Scanner fehlt |
| S06 | P1 | Parallele Uploads/Exporte, voller temporärer Speicher im isolierten Testsystem. | Quoten, kontrollierte Fehler, kein Serverstillstand, temporäre Dateien bereinigt. | Offen |
| S07 | P0 | Testkonto mit Assistenzprofil und erledigter Aufgabe; Audit, ZIP, Logs, DB prüfen. | Keine personenbezogene Leistungsstatistik; nur notwendige Einstellungen und Admin-Audit. | Offen |
| S08 | P1 | Benutzerwechsel, Abmeldung, Browser-Back, Download-Cache prüfen. | Keine fremden Sitzungsdaten oder vertraulichen Inhalte in der UI. | Offen |
| S09 | P0 | Abhängigkeits-/Image-Scan, Secret-Scan, SBOM; autorisierter Sicherheitstest im Testnetz. | Keine ungeklärten kritischen Findings; dokumentierte Ausnahmen und Fixplan. | Offen |
| S10 | P0 | Passwortwechsel/Wiederherstellung und MFA für Redaktion/QM/Admin, nach Umsetzung. | Rechte bleiben korrekt; Sessions angemessen widerrufen; MFA für privilegierte Rollen. | Offen (Funktion fehlt) |

## D. Barrierefreiheit und kognitive Usability
| ID | Prio | Voraussetzung / Schritte | Erwartetes Ergebnis | Status |
|---|---|---|---|---|
| U01 | P0 | Player, Login, Studio, Admin nur mit Tastatur bedienen. | Fokus sichtbar, Reihenfolge logisch, kein Tastaturfang, alle Aktionen erreichbar. | Offen |
| U02 | P0 | Screenreader (NVDA/VoiceOver), Schritte, Statuswechsel, Fehler, QR-Dialog. | Namen/Rollen korrekt; wichtige Änderungen angekündigt; sinnvoller Fokus. | Offen |
| U03 | P0 | 320 CSS-Pixel Breite und 200% Textzoom; relevante Ansicht 400% Reflow testen. | Kein Informations-/Funktionsverlust, keine verdeckten Hauptaktionen. | Offen |
| U04 | P1 | Kontraste für alle Zustände, Fokus, Eingabefelder; Touch-Ziele messen. | WCAG 2.2 AA als Ziel, 48 px als projektinterne Zielgrösse. | Offen |
| U05 | P0 | 10–20 freiwillige begleitete Mitarbeitende mit ungefährlichen Beispielaufgaben; Start, nächster Schritt, Hilfe, Pause, Abschluss. | Verständliche Orientierung, sichere Rückkehr, kein unnötiger Druck. Qualitativ dokumentieren, keine personenbezogene Rangliste. | Offen |
| U06 | P1 | 3–5 Betreuungspersonen erstellen und ändern je eine Bildanleitung, ohne IT-Anleitung. | Redaktionsaufwand und Verständnis akzeptabel; Stolperstellen erfassen. | Offen |
| U07 | P1 | Deutsche und einfache Variante, lokales Vorlesen, Audio/Video mit alternativer Erklärung. | Inhalt fachlich gleichwertig; bei fehlender Stimme klare Alternative; kein Autoplay. | Offen |
| U08 | P1 | PDF visuell und mit Screenreader prüfen; PDF/UA-Prüfwerkzeug einsetzen. | Zeichen erhalten, verständliche Lesereihenfolge, keine abgeschnittenen Inhalte; PDF/UA-Ziel gesondert vereinbaren. | Offen |

## E. Deployment, Datenintegrität und Last
| ID | Prio | Voraussetzung / Schritte | Erwartetes Ergebnis | Status |
|---|---|---|---|---|
| D01 | P0 | Separates Docker-Projekt, eigene Secrets, Compose build/up, Healthchecks, logs, Login, CRUD, Neustart. | Services healthy, PostgreSQL aktiv, Inhalte erhalten, kein Root-/Secret-Problem. | Offen |
| D02 | P0 | V0.7.1-PG-Testbestand mit Medien, Versionen, Benutzer/Geräten; Backup; V0.8 mit gleichem Volume starten. | Vollständige Migration, gleiche Inhalte/Prüfsummen; keine verlorenen Zuordnungen. | Offen |
| D03 | P0 | backup.sh und restore-check.sh im Testprojekt; Backup in frische isolierte DB; Anwendungsprüfung und Medienhashes. | Wiederherstellbar, Original unverändert; gültige Publikationen/Medien; RPO/RTO dokumentiert. | Offen |
| D04 | P0 | In separater Restore-DB Medien-/Publikationsverweise absichtlich fehlen lassen. | Integritätscheck verweigert Abnahme; Player fail-closed. | Offen (R08-05 reproduziert Teilfehler) |
| D05 | P1 | 500 Anleitungen, 250 Konten, 30 Redaktionen, 100 gleichzeitige synthetische Nutzer; gemischte Listen-, Medien- und Statusabrufe. | Vorläufig p95 für normale Anleitungsansicht ≤2 s im lokalen Netz, keine 5xx, Ressourcen-/DB-Metriken dokumentiert; Ziel fachlich bestätigen. | Offen |
| D06 | P1 | Parallel Revisionen, Freigaben, Stammdaten, Registrierung unter PostgreSQL; wiederholt ausführen. | Keine doppelten offenen Versionen, eindeutige Publikation, keine Mehrfachregistrierung. | Offen |
| D07 | P1 | Prozess-/Containerneustart bei laufender Anleitung und Export. | Klare Unterbrechung, keine beschädigte Revision, keine Datenverluste. | Offen |
| D08 | P2 | OpenShift-Testcluster, Restricted-SCC/variable UID, Route, Secrets, PVC, mehrere Replicas. | Keine privilegierten Container; Healthchecks, Zugriff, Medien, Export, DB-Migration funktionieren. | Offen (spätere Phase) |

## Testprotokoll-Vorlage je Fall
Test-ID | Build/Commit | Datum | Umgebung/Browser | Testdaten | Erwartung | Tatsächliches Ergebnis | Status | Beleg/Screenshot/Log | Fehler-ID | Nachtestdatum | fachliche Freigabe.

## Freigaberegel
Vor V0.8.1: alle 36 automatisierten Fälle grün, Upgrade erneut bestanden; keine neuen kritischen Findings. Vor Pilot: zusätzlich alle pilotrelevanten P0-Abnahmefälle auf realer Testinfrastruktur bestanden, Risiken durch fachliche Verantwortliche dokumentiert, Datenschutz und tatsächliche Usability geprüft. OpenShift bleibt optional und kein Blocker für die erste Docker-Phase. Testfälle und vorgeschlagene Grenzwerte mit Organisation abstimmen.
