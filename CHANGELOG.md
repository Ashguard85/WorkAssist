# V0.9.0 – 07.12.2026

- GUI-Review: Fokus, Sprunglink, Root-Schrift, responsive Tabellen, Statusmeldungen, Formularsemantik, Vorlesestopp, Textalternativen.
- Persönlicher Passwortwechsel mit aktueller Passwortprüfung, Rate Limit und Widerruf aller Sitzungen.
- Keine Passwort-/Code-Echos bei Auth-Validierungsfehlern; Sicherheitsheader auch bei frühem CSRF-Header-Fehler, Revalidierung statischer Dateien.
- Kein neues Schema. V0.8.2-Migration und Hotfix erhalten.
- Keine Produktivfreigabe; siehe Barrierefreiheit.md und Pilotfreigabe.md.

# V0.8.2 – 06.12.2026

- Auf V0.8.1 Hotfix 1 aufgebaut, keine neuen Fachfunktionen.
- Alembic-Migrationshistorie, zentraler DB-Code, SHA-256-Prüfsummen und Integritätsaudit.
- Vier Indizes, SQL-Bereichsfilter, RETURNING für bedingte Updates.
- PostgreSQL-Teststack und Restore-Hashprüfung vorbereitet; reale Ausführung ausstehend.
- 53 Python- und 9 Node-Tests bestanden, SQLite-Upgrade mit 16 unveränderten Bestandstabellen.

# V0.8.1 – 05.12.2026

- R01: Medienreferenzen, Länge und Arbeitsgruppenbezug bei Publikationsvalidierung prüfen; Player unterbricht ungültige Anleitungen.
- R02: Lokale Unicode-Schriften im PDF; explizite Fehlermeldung statt Ersatzglyphen.
- R03: Sichtbare Pflichtinhalte und NFC-Normalisierung.
- R04: Festes einseitiges A5-Layout mit konstanter QR-Grösse.
- 12 Review-Tests übernommen, 17 zusätzliche Python- und 1 JavaScript-Test ergänzt. Keine Schemaänderung oder neue Fachfunktion.

# Changelog

## 0.8.0 – 2026-12-05 (Entwicklung)
- Revisionsgebundener PDF-Export (vollständig/visuell), Arbeitsplatzetiketten und QR-PNG; QR-Ziel bleibt über Revisionen hinweg stabil.
- Geschützter ZIP-Datenexport mit Medien, Metadaten und Prüfsummen; keine personenbezogenen Ausführungsprotokolle.
- Player-Direktzugriff via QR/Link, progressive native Kameraunterstützung und Rückfall auf Geräte-Kamera bzw. Linkeingabe.
- Arbeitsgruppenbezogener Material-/Werkzeugstamm; Kopie in bestehende Materialliste, keine rückwirkende Änderung publizierter Revisionen.
- Neue Funktionsmodule und additive Tabelle. Bestehender App-Kern sowie V0.7.1-Schutzmassnahmen beibehalten.
- 16 Python- und 8 Node-Tests erfolgreich; SQLite-Upgrade und QR-Decode erfolgreich. Echter Browsertest blockiert, Container-/PostgreSQL-/OpenShift-Tests offen. Kein Produktivrelease.

# Changelog

## 0.7.1 – 2026-12-04

- Korrektur der Revisionsfolge nach Rückzug, serverseitige Inhalts- und Freigabevalidierung.
- Ungültige Altveröffentlichungen nicht im Player ausgeben; Daten und Historie erhalten.
- Geschützter Publikationsstatus und blockierender Player bei Versions-/Verbindungs-/Zugriffsproblemen.
- Datenbankgestützte Anmelde- und Registrierungsbegrenzung, Sitzungsschutz und Transaktionsverbesserungen.
- Bereichsprüfung vor Upload, FFprobe-Format-Whitelist, SQL-Teilabrufe für Medienranges.
- Kontrastkorrektur, Tastaturfokus, Warnung vor Verlust laufender Aufgabe.
- Backup- und isolierte Restore-Prüfskripte (praktische PG-Prüfung ausstehend).
- Regressionstests und Upgrade-Prüfung. Keine neue Fachfunktion und keine Architektur-Grossmigration.
