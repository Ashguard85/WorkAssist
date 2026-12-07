# V0.9.0 – Technische und fachliche Freigabekriterien
V0.9.0 ist ein Pilotvorbereitungsstand, keine Freigabe. V0.8.3-Betriebsnachweise sind weiterhin verbindlich. Keine echten personenbezogenen Daten oder sicherheitskritischen Arbeiten in der Testinstallation.

| ID | Prüfung | Nachweis | Status |
|---|---|---|---|
| P09-01 | PostgreSQL 17: `sh deployment/postgres-verify.sh` | Gesamte Python-Suite auf isolierter DB grün | Offen |
| P09-02 | Backup, Restore in separater DB; Upgrade und zweiter Start | 18 Tabellen, Integritätsaudit 0 Fehler, Login/Medien/Export | Offen |
| P09-03 | Reales HTTP/HTTPS: Browser-Smoke, Geräte, Kamera, Mikrofon, Cookie-/CSP-Prüfung | Keine Fehler; Chromium/Firefox/Safari bzw. Zielgeräte | Offen |
| P09-04 | HTTPS, private Netzgrenzen, Secure-Cookie, keine direkte öffentliche App-Portfreigabe | Gültiges Zertifikat, Proxy und Firewall geprüft | Offen |
| P09-05 | Privilegierte Konten: MFA, Passwort-Rücksetzung, getrennte Rollen und Konten | MFA/Recovery noch nicht implementiert; Testkonten nicht im Pilot | Offen |
| P09-06 | Persönlicher Passwortwechsel | Altes Passwort ungültig, alle Sitzungen widerrufen, erneute Anmeldung | Automatisiert bestanden; Server-Nachtest offen |
| P09-07 | Uploadschutz, Schadsoftwareprüfung, Speicher-/Exportquoten | Keine ungeklärten kritischen Befunde; Scanner/Quoten offen | Offen |
| P09-08 | Lasttest 500 Anleitungen, 250 Konten, 100 gleichzeitige Nutzende | p95 <= 2s als Vorschlag, CPU/I/O/Fehlerquote inkl. Medienhashes | Offen |
| P09-09 | Barrierefreiheit gemäss Barrierefreiheit.md | P0 bestanden und Fachabnahme | Offen |
| P09-10 | Datenschutz, Aufbewahrung, Löschung, Hilfe und Stoppkonzept | Freigabe durch verantwortliche Personen | Offen |
| P09-11 | Datenbank-FK, Medienablage, Wartung | Rest-Risiken dokumentiert/abgenommen, keine verwaisten Daten | Offen |

Kein OpenShift-Deployment vor stabilem Docker-Betrieb. Kein React-/TypeScript-Umbau in diesem Release. Medienspeicher bleibt PostgreSQL, Prüfsummen werden unverändert geprüft; Kosten messen. Keine Datenbankschemaänderung in V0.9.0. Das vorhandene Handbuch V0.8.1 gilt weitgehend; neue Bedienhinweise siehe README. Keine garantierte Fehlerfreiheit.
