# WorkAssist V0.8 – Testprotokoll

Datum: 05.12.2026. Referenz: WorkAssist_V071_Stabilisierung.zip, SHA-256 `7de7d47ac449ef141295a611f23e2d7cdf06a7e621f868e427c871abca24a44c` (vor/nach Entwicklung identisch).

## Tatsächlich ausgeführt

| Prüfung | Ergebnis |
|---|---|
| Baseline V0.7.1 pytest | 12/12 bestanden |
| V0.8 pytest | 16/16 bestanden (12 bisherige + 4 neue Testfunktionen) |
| Node-Logiktests | 8/8 bestanden (6 bisherige + 2 QR-Link-Prüfungen) |
| SQLite-Upgrade V0.7.1 → V0.8 | 15 vorhandene Tabellen unverändert; neue Stammdatentabelle; SQLite-Integrität ok |
| QR-PNG | OpenCV hat die konfigurierte URL mit stabiler ID korrekt decodiert; QR bleibt über Revisionen gleich |
| PDF | Vollständig, visuell, Etikett; Extraktion der Texte, lange Texte, Sonderzeichen, Markierungen, Layout und historische Warnung geprüft; Muster via pdftoppm gerendert und visuell kontrolliert |
| Export-Rechte | Unangemeldet, Player, Admin, fremde Gruppen und Entwürfe werden entsprechend der Vorgaben gesperrt; falsche URL/Limits geprüft |
| ZIP | Manifest, Mediendateien und SHA-256-Prüfsummen geprüft |
| Stammdaten | Arbeitsgruppenrechte, Validierung, Duplikate und unveränderte publizierte Materialliste geprüft |
| Chromium echter lokaler Server | Start möglich, Navigation `ERR_BLOCKED_BY_ADMINISTRATOR`; keine E2E-Freigabe |
| Docker/PG, Backup/Restore, OpenShift | Nicht ausgeführt, Tools fehlen |
| Kamera, Mobilgeräte, Lasttest, Security-/WCAG-Audit | Nicht ausgeführt |

Testfälle sind keine vollständige Codeabdeckung. Keine nachgewiesenen Regressionen in den geprüften Abläufen. Verbleibende Risiken sind im Review-Status dokumentiert. Browser-Test `tests/browser_v08.py` ist mitgeliefert, aber hier nicht vollständig ausführbar.
