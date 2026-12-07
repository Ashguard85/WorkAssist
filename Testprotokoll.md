# WorkAssist V0.9.0 – Testprotokoll
Datum 07.12.2026 · Basis V0.8.2 · Keine Produktivfreigabe

| Prüfung | Ergebnis |
|---|---|
| Ausgangsstand Python | 53/53 bestanden |
| Release Python / API | 56/56 bestanden |
| Node.js Logiktests | 9/9 bestanden |
| SQLite Upgrade aus V0.8.2 | 18/18 Tabellen unverändert, 24 Integritätszähler 0 |
| Chromium GUI | 18 Ansichten × 4 Breiten; zusätzliche Textskalierung 200 % bei 1280 CSS-Pixeln; keine JS-Seitenfehler; in-process API-Brücke |
| Python-/JavaScript-/Shell-Syntax | Bestanden |
| PostgreSQL / Docker / OpenShift / Restore / Last | Offen; keine lokale Laufzeit verfügbar |
| Echter HTTP-Browserlauf | Blockiert: ERR_BLOCKED_BY_ADMINISTRATOR |
| Tatsächlicher Screenreader, vollständige WCAG-AA-Konformität, Zielgruppenabnahme | Offen |

65 automatisierte Python- und Node-Tests; GUI-Prüfungen zusätzlich, nicht in dieser Zahl enthalten. Keine Zusage vollständiger Fehlerfreiheit. Original-ZIP V0.8.2 unverändert (SHA-256). Die GUI-Prüfung nutzt den echten Anwendungscode und die echte API auf SQLite; Cookie-Transport, CSP, native Media-Uploads und Kamera sind in dieser Brücke nicht geprüft. Testfälle arbeiten ausschliesslich mit temporären Datenbanken und Beispieldaten.

## Neue API-Testfälle
1. Passwortwechsel erfordert aktuelles Passwort, verwirft zu kurze/identische Passwörter, widerruft beide bestehenden Sitzungen und sperrt das alte Passwort.
2. Passwortwechsel erfordert gültige Authentifizierung und Mutation-Header.
3. Ungültige Authentifizierungseingaben geben keine Geheimnisse zurück; früh abgewiesene Mutation erhält Sicherheitsheader.

## GUI-Prüfungen
`CHROMIUM_PATH=/usr/bin/chromium python tests/browser_accessibility.py` – Prüfergebnisse und Screenshots in `docs/test-evidence-v090/`. Ein Durchlauf erkannte einen Sprunglink-/Fokusbefund, der korrigiert wurde. Die Node-Teststubs kollidierten zunächst mit dem direkt gebundenen Sprunglink; dieser wurde in den bestehenden delegierten Klickhandler integriert, ohne Tests zu entfernen. Der abschliessende Nachweis steht in den Rohlogs.

## Nachtest auf dem Zielsystem
Siehe `Pilotfreigabe.md` sowie die zehn A11Y-Prüfungen in `Barrierefreiheit.md`. Besonders: alle Rollen, Passwortwechsel mit einem separaten Testkonto, bestehende QR-Codes und Exporte, Anleitungsrückzug bei laufender Arbeit, Datensicherung, Restore, HTTPS und Geräte. Vor produktiver Nutzung MFA/Recovery/Upload-Schutz und die vollständigen WCAG-Prüfungen abschliessen.
