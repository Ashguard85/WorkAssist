# WorkAssist V0.8.0 – Kritisches Review
05.12.2026 | Referenz: unverändertes Originalpaket V0.8
SHA-256: `a5a1404876007c5a5efab3104bbed359c98dda70f91e82f8a038c2b64e74d450`

## Ergebnisse
| Prüfung | Ergebnis |
|---|---|
| Bestehende Python-Tests | 16 bestanden (18,52 s) |
| Bestehende JS-Logiktests | 8 bestanden |
| Zusätzliche pytest-Fälle | 7 bestanden, 5 fehlgeschlagen (7,35 s) |
| SQLite-Upgrade V0.7.1 → V0.8 | 15 Bestandstabellen unverändert |
| PDF-Symbolprüfung | Text und gerenderte erste Seite kontrolliert; Durchmesserzeichen fehlt |
| Chromium End-to-End | Blockiert: ERR_BLOCKED_BY_ADMINISTRATOR |
| Docker/PostgreSQL/OpenShift | Nicht verfügbar; nicht getestet |
| WCAG/PDF-UA/Penetration/Last | Nicht vollständig geprüft |

Die Zählung 31/36 fasst drei getrennte Testläufe zusammen; sie ist kein Mass der Codeabdeckung. Der SHA-256 des Originals wurde vor und nach dem Review bestätigt. Keine Anwendungskorrekturen vorgenommen.

## Nachgewiesene Befunde
| ID | Priorität | Reproduktion | Erwartung / Korrektur | Referenz |
|---|---|---|---|---|
| R01 | P0 | In der isolierten Testdatenbank ein referenziertes Bild entfernen. Player-Status bleibt current, Detail HTTP 200. | Fehlerzustand statt gültiger Anweisung; Integritätsregeln und Restore-Checks für Medien; kein stiller Bildersatz. | app/main.py: content_is_valid, publication_status, published_one, versionout; app/static/media.js: mediaDisplay; R08-05 |
| R02 | P0 | ⌀ 4 mm im Schritt; vollständiges und visuelles PDF ersetzen ⌀ durch ■. | Unicode-fähige lokal eingebettete Schrift; Testmatrix technischer Zeichen und expliziter Fehler bei nicht abbildbaren Zeichen. | app/export_documents.py: document_pdf (Helvetica); R08-03; evidence/PDF-Durchmesserzeichen.png |
| R03 | P0 | Titel und einfache Anweisung nur U+200B. Erstellung 201, Einreichen 200. | Sichtbare Pflichtinhalte fordern, Unicode differenziert prüfen; gleiche Prüfung bei allen Freigabestufen und Altständen. | app/main.py: nonempty, validated, publication_content; R08-04 |
| R04 | P1 | Zulässige Titel: 200 W ergeben 2 A5-Seiten; A und Zeilenumbruch 99-mal plus B ergeben 10 Seiten. | Ein Etikett = eine Seite; definierte Kurzbezeichnung/Zeilenbegrenzung, QR-Grösse erhalten, keine unbemerkte Informationskürzung. | app/export_documents.py: document_pdf; R08-01, R08-02 |

R01 ist durch gezielte Fehlerinjektion nachgewiesen, kein nachgewiesener regulärer Löschweg in der UI. R03 ist beim Einreichen nachgewiesen; die Freigabestufen nutzen dieselbe Validierung, wurden in diesem neuen Test aber nicht durchlaufen. Die Fehler sind in V0.8 reproduziert, nicht sämtlich als neu eingeführte Regressionen identifiziert.

## Weitere Risiken aus statischer Prüfung (keine bestätigten neuen Laufzeitfehler)
| ID | Priorität | Feststellung | Empfohlene Validierung |
|---|---|---|---|
| A03 | P0 vor Pilot | `md.create_all` statt versionierter Migrationen; viele alte Beziehungen ohne FK. SQLite-Upgrade kein PG-Nachweis. | Alembic, Vorabprüfung von Altbeständen, FK/Index-Migration, wiederholbarer PG-Upgrade-/Restore-Test. |
| A04 | P1 | Medien bleiben in SQL; ZIP-Streaming belegt temporären Speicher; Browser lädt kompletten Download via blob(); Export-Semaphor nur je Prozess. | Reale Medienlast, Ressourcenlimits, Abbruch, Quoten, skalierbare Medienablage. |
| S02 | P0 vor Netzwerkbetrieb | Compose bindet lokal, HTTPS nicht integriert; Passwortwechsel/MFA fehlen weiterhin. | TLS, Secure-Cookies, MFA, Konto-Lebenszyklus, Sitzungswiderruf. |
| S05 | P1 | Formaterkennung ersetzt keine Schadsoftwareprüfung; Uploads bis 32 MiB, keine Gesamtquote. | Quarantäne, Scanner, Gruppen-/Speicherquoten, sichere Fehlermeldungen. |
| S01 | P1 | Login-Limits zählen auch erfolgreiche Anfragen am Ursprung. Hinter Proxy/NAT können viele legitime Nutzer dasselbe Limit teilen. | Auth-Lasttest mit 250 Konten, Proxy-Vertrauensgrenzen, Quotenstrategie. |
| Q01 | P1 | Dokumentenlenkung: keine Entwurfsübernahme/-verwerfung, keine Prüfkommentare, kein Vollvergleich. | Fachliche Anforderungen und Abnahmefälle, Rechte und Audit-Nachweis. |
| O01 | P1 | Anleitungszuordnung nur zu einer Arbeitsgruppe; Verwaltungsfunktionen teilweise. | Mehrfachzuordnung ohne Kopieren, vollständige RBAC-Matrix. |
| U01 | P0 vor Pilot | Kein echtes Browser-/WCAG-/Zielgruppenaudit; PDF nicht nach PDF/UA validiert. | Tastatur/Screenreader, Zoom, Mobilgeräte, einfache Sprache, kognitive Usability. |
| D02 | P0 vor Pilot | Restore-Check prüft Publikationsverweise und vier Tabellenanzahlen, aber keine vollständige Medienintegrität. | Restore in separater DB, Prüfsummen, vollständiger Funktionsablauf; R01 abdecken. |
| D01/T01 | P0 vor Pilot | Docker/PG, Last und Backup nicht praktisch validiert. | Separates Testsystem, reproduzierbare Abnahme, keine Freigabe anhand SQLite allein. |

## Entscheidung
V0.8 als Entwicklungsstand beibehalten. V0.8.1 sollte R01–R04 korrigieren, Regressionen wiederholen und die Architektur-/Betriebsvalidierung vorbereiten. Keine neue Fachfunktion erforderlich. Vor einem Pilotbetrieb sämtliche P0 inklusive Plattform- und Zielgruppentests schliessen. Prioritäten und Grenzwerte sind Review-Vorschläge; mit Brändi fachlich abzustimmen.
