# WorkAssist V0.8 – Review-Status (05.12.2026)

Die Stabilisierung aus V0.7.1 bleibt erhalten; neue Fachfunktionen sind getrennt implementiert. Historische Review-Matrix: `docs/Review-Status-V071.md`.

| Bereich | Stand |
|---|---|
| F01/F02/F03 | Regressionstests bestehen, echter Browser-Praxistest offen |
| S01/S09/S10 | Bisherige SQLite- und Logiktests bestehen, PG-Parallel-/Sicherheitsprüfung offen |
| A01 | Drei neue Python- und zwei JS-Funktionsmodule; vollständiger Umbau des Alt-Kerns offen |
| A02 | Bestehender FastAPI/JS-Stack fortgeführt; React/TS-Entscheidung offen |
| A03 | Neue additive Stammdatentabelle mit Fremdschlüssel; alle 15 Bestandstabellen im SQLite-Upgrade unverändert. Alembic und FK-Retrofit offen |
| A04 | Separater Medienspeicher offen, ZIP exportiert sequenziell in temporäre Datei |
| D01/D02/T01 | Kein Docker-/PG-/Restore-/Lasttest möglich; lokale Chromium-Navigation blockiert |
| E01 | PDF/QR/Etikett/ZIP implementiert, API und QR-Decodierung geprüft, Browser/Kamera offen |
| E02 | Gruppenbezogener Material-/Werkzeugstamm implementiert, API geprüft. Übernahme als Textkopie, keine Lagerverwaltung |
| E03/E04 | Persönliche PIN-/QR-Anmeldung und OpenShift offen |
| U01 | Brändi-Design beibehalten, neue PDF-Muster visuell geprüft. Kein vollständiger WCAG-/PDF-UA-/Zielgruppentest |

Alle weiteren Restaufgaben der historischen Matrix bleiben offen. Die Bezeichnung V0.8 beschreibt den funktionalen Entwicklungsstand und ist keine Pilot- oder Produktivfreigabe.
