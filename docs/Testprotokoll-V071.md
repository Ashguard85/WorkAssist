# WorkAssist V0.7.1 – Testprotokoll

04.12.2026 · isolierte Entwicklungsumgebung · keine Produktivfreigabe

## Ergebnis

- Unveränderte V0.7-Baseline: 5 API-Tests bestanden.
- V0.7.1: **12 API-Tests bestanden** (5 bisherige, 7 neue), keine übersprungenen Tests. SQLite; FastAPI TestClient; Python 3.13.
- **6 Node-Logiktests bestanden** (`node --test tests/player_status.test.cjs`), DOM und Fetch simuliert, keine Aussage über vollständige Browserdarstellung.
- Upgrade der unveränderten V0.7-SQLite-Datenbank mit Medien, Revisionen, Benutzern und Arbeitsplatz getestet. Alle vorhandenen Tabelleninhalte unverändert, neue Tabelle vorhanden, wiederholte Initialisierung idempotent; SQLite integrity_check erfolgreich.
- Python compileall, `node --check` aller App-Skripte, Shell-Syntaxprüfung beider Backup-Skripte bestanden.
- Kontrast Rahmen #788668 auf #FFFFFF: 3,88:1, auf #F5F8EE: 3,61:1. Kein vollständiges WCAG-Audit.
- Chromium-Browser-Smoke-Test gestartet, Navigation zum lokalen Testserver mit `ERR_BLOCKED_BY_ADMINISTRATOR` blockiert. Kein Browser-Pass behauptet.
- Docker, PostgreSQL und OpenShift nicht verfügbar. Backup-/Restore-Skripte nur syntaktisch geprüft. Kein tatsächlicher Restore-/Load-/Penetrationstest.

## Neue API-Tests

1. Rückzug, neue Revision, erneute Freigabe, stabile alte Rückzugsinformation.
2. Leerzeichen und Platzhalter sowie ungültige Altentwürfe abweisen.
3. Normaler Versionswechsel und konkurrierende Revisionsanforderung (200/409).
4. Anmeldebegrenzung (429), Ablauf, atomare parallele Reservierungen, Sitzungsbereinigung.
5. Ungültige Altveröffentlichung im Player verbergen, QM-Rückzug bleibt möglich.
6. Rotation des Sitzungs-Cookies, alte Sitzung widerrufen, Statusendpunkt berechtigungsgeschützt.
7. Exakte Medien-Bytebereiche, ungültige Ranges abweisen.

## Player-Logiktests

Rückzug, Versionswechsel, Netzwerk-/Berechtigungs-/Sitzungsfehler, Polling während Pause, verspätete Antwort für frühere Aufgabe, Offline-Ereignis. Test mit Stubs, kein vollständiges End-to-End-Szenario.

## Originalarchiv

SHA-256 vor und nach der Bearbeitung: `64ffd45ad939282bf4aa01b533bfff3d4f769cc4b332877993f7e8678ec8ab81`. Original unverändert.

## Vor einem Pilotbetrieb zwingend

Staging mit PostgreSQL und Docker, Datenbankmigration und Restore inklusive App-Start, TLS, reale Tablet-/Smartphone-Tests, Barrierefreiheit mit Nutzenden, Belastung/Parallelzugriffe und Sicherheit. Die neuen Tests weisen keine Regressionen in den getesteten Fällen nach; sie beweisen keine vollständige Fehlerfreiheit.
