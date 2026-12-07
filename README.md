# WorkAssist V0.9.0 – Pilotvorbereitung, Bedienung und Sicherheit

Entwicklungsstand für isolierte Praxistests, keine Pilot-/Produktivfreigabe. Basierend auf V0.8.2 einschliesslich Hotfix 1 (Anmeldung auf dem Zielserver durch den Anwender bestätigt). Die Rollen, Anleitungsformate und Brändi-Farben bleiben erhalten; die GUI wurde gezielt verbessert. Das rollenbezogene Handbuch V0.8.1 gilt für die Fachfunktionen weiterhin; Betriebshinweise hier haben Vorrang.

## Vor dem Upgrade: Daten sichern und separat prüfen

Nur bei einem direkten Upgrade von V0.8.1/Hotfix 1 werden zwei neue Tabellen `alembic_version` und `media_integrity` sowie vier Indizes ergänzt. Bestehende 16 Tabellen werden nicht umgeschrieben. Die Migration läuft beim Start automatisch und berechnet die SHA-256-Werte des aktuellen Medienbestands. Bei umfangreichen Beständen kann der Erststart länger dauern. Während Migration/Wiederherstellung nicht mit Arbeitsanleitungen arbeiten. Keine zweite App-Version parallel auf derselben Datenbank betreiben: ältere Versionen schreiben keine Prüfsummen.

Auf dem Docker-Host (nicht in der Container-Konsole) aus dem entpackten Verzeichnis:

```sh
umask 077
docker exec workassist-db pg_dump -U workassist -d workassist -Fc > workassist-vor-v090-upgrade.dump
test -s workassist-vor-v090-upgrade.dump
docker exec -i workassist-db pg_restore --list < workassist-vor-v090-upgrade.dump
```

Vorher einen neuen, noch nicht existierenden Dateinamen wählen und Exitcodes kontrollieren. Eine lesbare Dump-Liste allein ist kein Restore-Nachweis. Backup geschützt aufbewahren. Vor einem Update möglichst eine separate Staging-DB aus dem Dump wiederherstellen und dort V0.9.0 prüfen. Die echte PostgreSQL-Migration ist in der Entwicklungsumgebung nicht ausgeführt worden.

## Portainer-Update (bestehender Stack)

1. ZIP auf dem Docker-Host separat entpacken, Stack und Volume unverändert lassen.
2. Optional vorab den isolierten PostgreSQL-Test ausführen (siehe unten).
3. Neues Image bauen:

```sh
cd workassist-v090
docker build -t workassist:0.9.0 .
```

4. Im bestehenden Portainer-Stack nur `image: workassist:0.8.2` (oder aktuelles Hotfix-Image) zu `image: workassist:0.9.0` ändern. `pull_policy: never` für das lokal gebaute Image beibehalten. Stack aktualisieren; erneutes Pull nicht erzwingen.
5. App-Logs, Healthcheck und Datenbankstatus prüfen. Die bisherige `DATABASE_URL`, `DB_PASSWORD`, `BOOTSTRAP_PASSWORD`, `PUBLIC_BASE_URL`, `COOKIE_SECURE`, Ports und Datenbankablage unverändert lassen.
6. Mit bestehenden Konten anmelden und den Nachtest unten durchführen. Die Änderung des Bootstrap-Passworts ist kein Passwort-Reset.

Keine Datenbank löschen, kein `down -v` auf dem bestehenden Stack. Bei einem Fehlschlag App stoppen, Logs sichern, Ursache prüfen. Bei notwendigem Rollback vorherigen Image-Stand zusammen mit separat validiertem Pre-Upgrade-Dump verwenden (Daten seit Backup separat sichern); kein ungeprüftes Downgrade und keine Datenbank überschreiben.

## Isolierter PostgreSQL-Test

```sh
sh deployment/postgres-verify.sh
```

Startet einen eigenen zufällig benannten Compose-Teststack ohne veröffentlichte Ports, mit separater leerer PostgreSQL-17-Datenbank. Der Testcontainer führt die Python-Tests aus, die Testdatenbank wird danach entfernt. Keine bestehenden Volumes oder Konten werden eingebunden. Docker Compose v2 mit `--wait` erforderlich; Images/Abhängigkeiten beim ersten Build laden. Nicht in der Entwicklungsumgebung ausgeführt. Testausgabe sichern. Dies ist ein Frischinstallations-/API-Test, **kein** PostgreSQL-Upgrade- oder vollständiger Restore-Nachweis für den eigenen Bestand.

## Integritätsprüfung nach Upgrade

```sh
docker exec workassist python -m app.integrity_audit
```

Liest Daten in einer konsistenten Transaktion; keine Reparaturen, keine Kontodaten oder Medieninhalte in der Ausgabe. Alle Zähler sollten 0 sein; bei Abweichungen Fehler untersuchen, nicht die Prüfsummen neu berechnen. Rückgabecode 1 bei Befunden. Prüft relationale Verweise, Publikationszeiger, Prüfsummen, Längen und Medienreferenzen in allen Revisionen. Keine vollständige fachliche Inhaltsprüfung oder Prüfung von PDF/UA.

Nachtest: Login aller Rollen, vorhandene Anleitungen/Medien, neue Bilder hochladen, neue Revision freigeben, QR/PDF/ZIP exportieren, registriertes Tablet nutzen, Player bei Rückzug und Netzwerkunterbruch beobachten. Weitere Testfälle siehe `Testprotokoll.md` und ursprünglichen Katalog `docs/Testfallkatalog-V08.md`.

## Frischinstallation (alternativ)

`cp .env.example .env`, eigene URL-taugliche Datenbank- und Bootstrap-Passwörter setzen (mind. 12 Zeichen für Bootstrap), `docker compose up -d --build`. Standardport 8080 an Loopback. Für Netzwerkbetrieb HTTPS-Reverse-Proxy mit gültigem Zertifikat und `COOKIE_SECURE=1` einsetzen. HTTP-LAN nur isoliert mit synthetischen Testdaten und ohne öffentliche Portweiterleitung. Demo-Konten nur in Testumgebungen; siehe `docs/README-V081.md` (historische Installationsbefehle nicht für dieses Release verwenden).

## Technische Änderungen

- `app/db.py`: zentrale SQLAlchemy-Metadaten und Connection Setup.
- `app/migration.py`, `app/migrations/`: Alembic-Baseline und additive Folgemigration. Baseline prüft das Vorhandensein erwarteter Spalten; keine vollständige strukturelle Bestandsvalidierung. Migration und Bootstrap serialisiert; SQLite mittels BEGIN IMMEDIATE, PostgreSQL mittels transaktionsbezogenem Advisory Lock. Historische Migrationen nicht nachträglich ändern; künftige Änderungen als neue Revisionen.
- SHA-256 für hochgeladene Medien (nach Bildoptimierung) und einmaliger Bestandsabgleich. Hash fehlt oder stimmt nicht: kein Abruf, keine gültige Player-Anleitung, kein Export. Auch historische Exporte blockiert. Start schreibt beschädigte oder fehlende Prüfsummen nach erfolgter Migration nicht automatisch neu. Hash prüft nachträgliche Änderungen, nicht die fachliche Richtigkeit oder eine bereits vor Migration erfolgte Beschädigung. Kein Manipulationsschutz gegen einen privilegierten Angreifer, der Daten und Hash verändert.
- Hashes werden bei Gültigkeitsprüfung und Medienabruf serverseitig neu berechnet. Kein BLOB-Transfer zur App für die Prüfung; höhere Datenbank-CPU/I/O bei vielen grossen Medien. Vor Pilot Lasttests durchführen. Daten liegen weiter in PostgreSQL; kein Objektspeicherwechsel.
- Neuer Fremdschlüssel der Prüfsummentabelle, SQLite-FK-Prüfung aktiv; bisherige Tabellenbeziehungen lediglich auditiert, noch nicht durchgängig mit FK abgesichert. Vier Indizes; Arbeitsgruppenfilter vor Laden der Revisionen in SQL; API-Antwortformat unverändert, keine Pagination.
- Bedingte UPDATEs (Entwurf, Status, Geräteregistrierung) nutzen RETURNING statt rowcount. Auth-Hotfix unverändert.
- Restore-Check erweitert: PostgreSQL-Hash-/Längenprüfung für V0.8.2-Dumps, ältere Dumps benötigen ein separates Validierungsverfahren. Das Skript ist für den Compose-Stack mit Service `db` gedacht; Portainer-Umgebung nicht blind damit bearbeiten.

## Grenzen und nächste Version

V0.9.0: siehe Testprotokoll.md, Barrierefreiheit.md und Pilotfreigabe.md. Kein Produktiveinsatz ohne betriebliche Freigabe.

## V0.9.0 – Bedienhinweise
- Persönliche Konten: «Passwort ändern» in der Navigation bzw. im Player unter Einstellungen. Aktuelles und neues Passwort eingeben; danach werden alle Sitzungen dieses Kontos widerrufen. Neu anmelden. Gemeinsame Arbeitsplätze haben kein persönliches Passwort. MFA und administrativer Reset noch nicht vorhanden.
- Im Player: Schriftgrösse Standard/Gross/Sehr gross (Root 100/125/150 %), Sprache, Arbeitsmodus und Vorlesen. Einstellungen gelten bis zum Neuladen/Abmelden; dauerhafte Zuordnung per Admin-Profil. Vorlesen kann jederzeit über «Vorlesen stoppen» beendet werden.
- Tabellen sind auf schmalen Bildschirmen innerhalb des Tabellenbereichs scrollbar. Der Sprunglink zum Inhalt ist per Tab erreichbar.
- Keine Schemaänderung gegenüber V0.8.2; bei älteren Versionen laufen die bestehenden Migrationen. Vor Update immer Backup und Restore-Nachweis auf separater Instanz.
- GUI-Prüfung: `CHROMIUM_PATH=/usr/bin/chromium python tests/browser_accessibility.py` (Dev-Abhängigkeiten erforderlich). Test arbeitet mit temporärer DB und ggf. API-Brücke. Zusätzlich `tests/browser_v08.py` auf einem System mit normaler Browsernavigation ausführen (echter HTTP-Smoke-Test).
- Für HTTPS einen vertrauenswürdigen Reverse Proxy einrichten; `PUBLIC_BASE_URL=https://...` und `COOKIE_SECURE=1`. Keine öffentliche Freigabe des ungeschützten App-Ports. Das lokale HTTP-Testsetup nur in isolierter Umgebung mit Testdaten betreiben. Keine MFA/Schadsoftwareprüfung in dieser Version.
