# WorkAssist V0.7.1 – Review-Massnahmen

Datum: 04.12.2026. Baseline: unverändertes V0.7-Archiv. Feature-Freeze bleibt aktiv. Keine Produktivfreigabe.

| ID | Status | Massnahme / Restaufgabe |
|---|---|---|
| F01 | Korrigiert, API getestet | Neuaufsetzen aus zuletzt zurückgezogener Revision; Identität/Historie erhalten. Doppelte offene Revisionen gesperrt. |
| F02 | Korrigiert, API getestet | Nichtleere Pflichtfelder; Platzhalter vor Einreichung/Freigabe/Publikation abweisen. Ungültige Altveröffentlichungen im Player verbergen. Fachliche Verständlichkeit bleibt manuelle Prüfung. Altdaten mit ungültiger unveränderlicher Nummer brauchen separaten Korrekturprozess. |
| F03 | Implementiert, API und JS-Logik getestet | Statusprüfung, zeitgesteuerte Abfrage, Stopp bei Rückzug/Update/Netzausfall/Berechtigungsverlust. Browser-Praxistest offen. Kein garantierter Echtzeit-Stopp. |
| S01 | Wesentlich korrigiert, API getestet | Atomare DB-Limits, Hash-Aufwand unbekannter Konten, Ersetzen alter Browser-Sitzung, Bereinigung abgelaufener Sitzungen. Lasttest und Proxy-Konfiguration offen. |
| D01 | Blockiert | Docker und PostgreSQL fehlen in der Testumgebung. Keine Freigabe für Betrieb. |
| D02 | Vorbereitet | Backup- und isoliertes Restore-Testskript; Shell-Syntax geprüft, praktischer PostgreSQL-Restore offen. |
| A01/A02 | Offen | Keine grosse Architekturänderung in Patchrelease. Separater Auth-Modul als erster Schritt; FastAPI und bestehendes JS bleiben. |
| A03 | Teilweise | Additive Drosselungstabelle; Upgrade mit SQLite geprüft, Transaktionen für Lebenszyklus und Geräte verbessert. Alembic, vollständige Fremdschlüssel und PG-Paralleltests offen. |
| A04 | Teilweise | Range-Anfragen lesen nur den benötigten DB-Ausschnitt; vollständige Abrufe weiterhin im RAM; separater Medienspeicher und Quoten offen. |
| S02 | Teilweise | HSTS bei sicheren Cookies, lokale Bindung unverändert. TLS-Integration, MFA, Passwortwechsel und Recovery offen. |
| S05–S10 | Teilweise | FFprobe-Demuxer-Allowlist, frühe Upload-Bereichsprüfung, Sitzungsbereinigung und Transaktionsschutz. Malware-Scan, Quoten, Dependency-Scan, vollständiges Audit und PG-Race-Tests offen. |
| Q01 | Teilweise | Rückzug/Neuerstellung und Validierung repariert. Entwurfsübernahme/-verwerfen, Kommentare, vollständiges Audit, Gültigkeitsdaten und Wiederherstellung älterer Stände offen. |
| O01 | Offen | Organisationsverwaltung und Mehrfachzuordnung folgen separat. |
| U01 | Teilweise | Rahmenfarbe 3,88:1 auf Weiss und 3,61:1 auf Hintergrund; Fokus für Textareas; Warnung vor Fortschrittsverlust. Systematisches WCAG-/Zielgruppen-Audit offen. |
| T01 | Teilweise | 12 API-Tests, 6 JS-Logiktests, SQLite-Upgrade, Syntaxprüfung. Browser, Lasttest, Security-Audit und PG fehlen. |
| E01–E04 | Zurückgestellt | PDF, Anleitungs-QR, Stammdaten, persönliche PIN/QR und OpenShift bleiben spätere Schritte. |

Die ursprünglichen Review-Feststellungen bleiben als Backlog bestehen, soweit nicht ausdrücklich als korrigiert bezeichnet. Keine Umstellung auf React/TypeScript, keine Medienmigration und keine personenbezogene Fortschrittsaufzeichnung in diesem Release. 
