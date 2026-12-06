# WorkAssist V0.8.1 Hotfix 1 – BUG-082-01

Praxistest: HTTP 429 bereits beim ersten Anmeldeversuch; auth_attempts leer. Ursache wahrscheinlich INSERT-rowcount-Auswertung. SQLAlchemy dokumentiert, dass rowcount für INSERT nicht verlässlich ist. Wird eine HTTPException innerhalb engine.begin ausgelöst, wird die Reservierung zurückgerollt. Daher kann die Tabelle leer bleiben. Die tatsächliche Treiberausgabe beim Anwender ist noch nicht gemessen.

Korrektur: atomarer UPSERT mit RETURNING des Schlüssels. Keine Änderung der Limits, Transaktionen, Passwörter oder Datenbankstruktur. Gilt für Benutzeranmeldung und Geräteregistrierung. SQLite >= 3.35 und PostgreSQL unterstützen RETURNING.

## Installation auf dem Docker-Host (Portainer)

1. Backup der Datenbank gemäss README erstellen. Bestehenden Stack und Datenbankvolume beibehalten.
2. ZIP entpacken, in workassist-v081-hotfix1 wechseln.
3. `docker build -t workassist:0.8.1-hotfix1 .`
4. Im vorhandenen Portainer-Stack ausschliesslich App-Image auf `workassist:0.8.1-hotfix1` ändern, `pull_policy: never` beibehalten. Keine Datenbank löschen, keine Passwörter ändern. Stack aktualisieren (kein erzwungenes erneutes Pull des lokalen Images).
5. Erneut anmelden. Erwartung: richtiges Passwort -> Anmeldung, falsches Passwort -> normale Fehlermeldung statt sofortiger 429.

Optional vor oder nach dem Update auf dem Docker-Host aus dem entpackten Verzeichnis:
`docker exec -i workassist python - < tests/probe_postgres_auth.py`
Der Test nutzt nur eine transaktionslokale temporäre Tabelle und führt abschliessend einen Rollback aus; keine Konten oder bestehenden Zähler werden verändert. Er zeigt die alte rowcount-Ausgabe und prüft die neue RETURNING-Logik gegen die reale PostgreSQL-Instanz. Nicht in dieser Entwicklungsumgebung ausgeführt.

## Validierung

Die Regressionstests simulieren einen Treiber, der bei INSERT rowcount=-1 meldet, unter SQLite. Zusätzlich Paralleltest und bestehende Tests. PostgreSQL-SQL wurde kompiliert; realer PostgreSQL-Test und Docker-Build sind hier nicht möglich. Hotfix vorläufig, bis auf Zielsystem bestätigt.

Testlauf: 47 Python-Tests bestanden, 9 JavaScript-Tests bestanden.
