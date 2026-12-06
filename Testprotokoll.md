# WorkAssist V0.8.1 – Testprotokoll
Datum: 05.12.2026. Keine Produktivfreigabe.

## Tatsächlich ausgeführte Tests

| Prüfung | Ergebnis |
|---|---|
| Unveränderte V0.8 mit 12 Review-Tests | 23/28 Python-Tests bestanden, 5 erwartete Fehler reproduziert (16,29 s) |
| V0.8.1 mit unveränderten Review-Tests | 28/28 Python-Tests bestanden (16,40 s) |
| V0.8.1 mit 17 zusätzlichen Grenzfalltests | 45/45 Python-Tests bestanden (20,64 s) |
| Node-Logiktests (inkl. neuem Test für invalid-Status) | 9/9 bestanden |
| Python/JS/Shell-Syntax | Bestanden |
| SQLite-Upgrade V0.8 → V0.8.1, mit Bestand inkl. Stammdaten, Medien, Revisionen, Arbeitsplatz | 16/16 Bestandstabellen unverändert; SQLite integrity_check ok |
| PDF-Render (pdftoppm) | Volle und visuelle Anleitung mit Durchmesserzeichen sowie Etikett mit 200 W geprüft |
| QR-Decodierung gerenderter Etiketten (OpenCV) | 3/3, erwartete URL korrekt (Maximaltitel, mehrzeiliger Titel, technische Zeichen) |
| Echter Browser | System-Chromium gestartet, Navigation zu lokalem Testserver blockiert: ERR_BLOCKED_BY_ADMINISTRATOR |
| Docker/PostgreSQL/OpenShift | Tools fehlen, nicht ausgeführt |
| Backup/Restore, Last, WCAG/PDF-UA, Zielgruppe | Nicht ausgeführt |

## Regressionen
Die zwölf originalen Review-Tests wurden unverändert übernommen. Alle fünf vormals fehlgeschlagenen Fälle bestehen jetzt. 17 zusätzliche Python-Testfälle (inklusive parametrisierter Fälle) prüfen fehlende, verkürzte und fremd zugeordnete Medien auf allen Player- und Exportpfaden, unsichtbare Unicode-Zeichen, NFC-Normalisierung und ungültige Altveröffentlichungen, technische Zeichen in mehreren PDF-Layouts, explizite Ablehnung nicht unterstützter Zeichen und Etiketten mit Bild und langer Anleitungsnummer. Der zusätzliche Node-Test prüft die Sperre bei `invalid`.

54 automatisierte Testfälle insgesamt (45 Python + 9 JS), keine Fehler in diesen Testläufen. Keine Aussage über vollständige Codeabdeckung oder Fehlerfreiheit. Rohprotokolle unter `docs/test-evidence-v081/`. Original-ZIPs unverändert (SHA-256 geprüft).

Medienprüfung deckt Existenz, gespeicherte Länge und Gruppenzuordnung ab. Gleich lange beschädigte Dateien werden nicht zuverlässig erkannt; kein vollständiger Hash-/Restore-Test. Browser-Logiktest ersetzt keinen E2E-Test. PDF-Schrift und PostgreSQL-Abfragen müssen im Docker-Image praktisch bestätigt werden.
