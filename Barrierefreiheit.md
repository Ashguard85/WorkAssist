# WorkAssist V0.9.0 – Barrierefreiheitsreview
Stand: 07.12.2026 · Entwicklungsstand / keine WCAG-Zertifizierung

## Ziel und Prüfrahmen
WCAG 2.2 AA (https://www.w3.org/TR/WCAG22/) als Entwicklungsziel; kognitive Zugänglichkeit, einfache Sprache, respektvolle Gestaltung und Datenschutz als zusätzliche Projektziele. Bedienelemente möglichst mindestens 48 CSS-Pixel hoch, nicht nur die WCAG-AA-Mindestgrösse von 24 CSS-Pixeln. Die folgenden Ergebnisse gelten für die geprüften Ansichten, nicht pauschal für alle Inhalte oder Endgeräte.

## Korrekturen
| Thema | Änderung | Kriterien (Auswahl) |
|---|---|---|
| Tastatur und Orientierung | Sprunglink fokussiert Hauptinhalt; Seitenwechsel fokussiert Hauptüberschrift; Einstellungen behalten Fokus; Schrittbearbeitung fokussiert Schrittüberschrift | 2.1.1, 2.4.1, 2.4.3, 2.4.7 |
| Lesbarkeit | Schriftpräferenzen skalieren Root-Schrift (100/125/150 %); Rem-basierte Schrift und Abstände; mobile Umbrüche, grössere Navigationsbeschriftungen | 1.4.4, 1.4.10 |
| Layout | Grid-Spalten schrumpfbar; 320px ohne Seitenüberlauf; Tabellen separat scrollbar, mit beschrifteter Region und Hinweis | 1.4.10 |
| Semantik | Eine H1 pro Ansicht, Spaltenköpfe mit scope, eindeutige Namen wiederholter Tabellenaktionen, aktive Checklistenposition | 1.3.1, 2.4.6, 4.1.2 |
| Rückmeldungen | Getrennte Status-/Alert-Live-Regionen; Suchtrefferanzahl; Materialvorbereitung erklärt deaktivierten Start; Schrittzahl am Titel | 3.3.1, 3.3.2, 4.1.3 |
| Sprache und Medien | Vorlesen separat stoppbar; lokale Stimme; Textalternativen und Bedeutung von Markierungen im Editor erläutert | 1.1.1, 1.2.x (teilweise) |
| Authentifizierung | Autocomplete für Benutzer/Passwort/Code; Passwortmanager/Paste nicht blockiert; persönliche Passwortänderung; verständliche Rückmeldung | 3.3.8, 3.3.1 |
| Kontrast | Brändi-Farben erhalten; sichtbare Rahmen, Fokusindikator; Anpassung Forced Colors | 1.4.3, 1.4.11, 2.4.7 |

## Automatisierter GUI-Prüfumfang
Echtes Chromium mit Original-HTML/CSS/JS und echten FastAPI-Routen auf temporärer SQLite-Datenbank. Da die Umgebung Browsernavigation blockiert, wurden HTML/CSS/JS lokal injiziert und API-Anfragen über eine In-Process-Brücke ausgeführt; kein vollständiger HTTP-/CSP-/Cookie-/Kamera-End-to-End-Test. Kein simuliertes UI-Mockup. 18 Ansichten (Anmeldung, Player-Start, Einstellungen XL, Vorbereitung, Arbeitsschritt, Kontrolle, Studio-Liste, Editor, Vorschau, Medienbibliothek, Stammdaten, QM-Liste, QM-Detail, Admin Benutzer, Organisation, Profile, Arbeitsplätze, Passwortwechsel), jeweils 1280/768/390/320 CSS-Pixel, kein horizontaler Seitenüberlauf (Tabellen dürfen intern scrollen); zusätzlich Root-Textgrösse 200 % bei 1280 CSS-Pixeln. DOM-Prüfung auf Formularlabels, Button-Namen und genau eine H1. Sprunglink, Tastatur-Fokus, Einstellungen, QR-Dialog Escape/Fokusrückkehr, Vorbereitung, Pause, Kontrolle, Editor-Schrittfokus, Entwurf/Freigabe/Veröffentlichung/Player-Abschluss und Passwort-Fehleranzeige getestet. Kein axe-Audit, keine tatsächliche Screenreader-Sprachausgabe. Screenshots siehe docs/test-evidence-v090/gui/.

## Kontrastberechnung (sRGB, ausgewählte Grundfarben)

| Paar | Verhältnis | Ziel |
|---|---:|---|
| #26351A auf #94C11F | 6,17:1 | Normaltext 4,5:1 |
| #405E13 auf Weiss | 7,42:1 | Normaltext 4,5:1 |
| #526046 auf #F5F8EE | 6,26:1 | Normaltext 4,5:1 |
| #788668 auf Weiss | 3,88:1 | UI-Grenze 3:1 |
| #788668 auf #F5F8EE | 3,61:1 | UI-Grenze 3:1 |
| #1748A3 auf Weiss | 8,43:1 | Fokus sichtbar |

Nur Farbpaare, keine vollständige Prüfung aller Zustände oder Inhalte.

## Manuelle Freigabeprüfungen (alle OFFEN)
| ID | Prüfung | Soll / Nachweis |
|---|---|---|
| A11Y-01 P0 | NVDA + Firefox/Chrome, VoiceOver + Safari/iPad: Anmeldung, Player, Editor, QM, Admin | Labels, Rollen, Status, Dialoge und Schrittwechsel verständlich angesagt; keine Tastaturfalle |
| A11Y-02 P0 | Ausschliesslich Tastatur; Navigation, Tabellen, Dialog, Markerposition, Fehler, Export | Alle Aktionen erreichbar; Fokus sichtbar, sinnvoll und nicht verdeckt; Escape funktioniert |
| A11Y-03 P0 | 200 % Textzoom, 400 % Browserzoom, 320px, Hoch-/Querformat, individuelle Schriftgrösse | Kein Verlust von Inhalt/Aktionen; Tabellen separat scrollbar |
| A11Y-04 P0 | Kontrast sämtlicher Zustände, hoher Kontrast/Forced Colors, Fokus | Normaltext >=4,5:1; grosser Text >=3:1; notwendige UI-Grenzen >=3:1; keine reine Farbcodierung |
| A11Y-05 P0 | Bildmarkierungen ohne Sicht; Audio ohne Ton; Videos ohne Bild/Ton | Fachlich gleichwertige Textalternativen, Untertitel, ggf. Audiodeskription. Synchronisierte Untertitel fehlen derzeit. |
| A11Y-06 P0 | Rückzug/Netzunterbruch/Anmeldeablauf bei laufender Aufgabe | Verständlicher Stopp, keine veraltete Ausführung; Reaktionszeit dokumentieren |
| A11Y-07 P0 | Begleitete freiwillige Tests mit ungefährlichen Beispielaufgaben | Aufgabe finden, verstehen, Hilfe/Pause nutzen, Fehler korrigieren. Software bewerten, keine persönlichen Leistungsdaten. |
| A11Y-08 P1 | Redaktion mit Bild-/Audio-/Videoerstellung und verständlicher Sprache | Inhalte ohne IT-Hilfe erstellen, Textalternativen kontrollieren; einfache Sprache fachlich prüfen |
| A11Y-09 P1 | PDF per Screenreader und PDF/UA-Prüfer | Lesereihenfolge, Tags, Alternativtexte und Druck prüfen. PDF/UA derzeit nicht nachgewiesen. |
| A11Y-10 P0 | Passwortmanager, Einfügen, Fehler, Zeitlimits | Keine unnötigen kognitiven Hürden, verständlicher Ablauf, Rückkehr nach Login |

## Freigabegrenzen
Keine Zusage vollständiger WCAG-AA-Konformität. Browser-Zoom auf realen Geräten, vollständiger Tastatur-/Screenreader-Audit, synchronisierte Untertitel, Audiodeskription, PDF/UA und Zielgruppenvalidierung offen. Die Software kann keine sichere Maschinenausführung garantieren. Texte und Medien müssen fachlich freigegeben werden. Kein produktiver Einsatz bis alle kritischen Befunde geprüft und freigegeben sind.
