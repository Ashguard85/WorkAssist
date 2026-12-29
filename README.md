# WorkAssist 1.0.0

27. Dezember 2026 · Update von 0.9.1 · Deutsch (Schweiz)

WorkAssist unterstützt Mitarbeitende bei Arbeitsanleitungen. Die Redaktion erstellt Inhalte, das Qualitätsmanagement prüft und veröffentlicht sie. Die Administration verwaltet Zugänge, Organisation und Arbeitsplätze.

**Vor dem Update** zuerst [Portainer und Wiederherstellung](docs/WorkAssist_V100_Portainer.md) lesen. Version 1.0.0 führt eine Datenbankmigration durch und startet standardmässig im Geschäftsbetrieb. Dafür sind HTTPS, sichere Cookies, ein dauerhaft gesicherter MFA-Schlüssel und ein intern erreichbarer ClamAV-Dienst vorgesehen. Alte Sitzungen der Administration, Redaktion und des QM werden beim Übergang beendet.

## Pakete

| Datei | Inhalt |
|---|---|
| `WorkAssist_V100_Git_Deploy.zip` | 30 Dateien direkt im Build-Kontext, einschliesslich Punktdateien. Anwendung, Migrationen, Dockerfile, Compose, Abhängigkeiten und Variablenvorlage. |
| `WorkAssist_V100_Full_Release.zip` | Ordner `workassist-v100/` mit identischen Deploy-Dateien, Betriebsunterlagen, Quelltests, historischen Unterlagen und Excel-Prüfplan. Nur intern verwenden. |
| `WorkAssist_V100_Praxistestprotokoll.xlsx` | 66 offene Praxistests. Die zwölf neuen Sicherheitstests beginnen im Blatt «Praxistests» in Zeile 59. |

## Orientierung

- [Handbuch für alle Rollen](Handbuch.md) mit Anmeldung, Ersatzcodes, Kontowiederherstellung und Bedienung.
- [Sicherheitskonzept und Grenzen](docs/Security.md) mit Rollen, Fristen, Datenhaltung und Betriebsaufgaben.
- [Prüfergebnisse](Testprotokoll.md), [Review](Review-Status.md) und [Barrierefreiheit](Barrierefreiheit.md) mit den Prüfungen der Version 1.0.0.
- [Freigabe vor Ort](Pilotfreigabe.md) mit offenen Punkten für IT, QM und Fachbereich.
- [Änderungen](CHANGELOG.md) und historische Dokumente unter `docs/`. Für 1.0.0 gelten die Angaben in dieser README und den oben verlinkten aktuellen Dokumenten.

## Neuinstallation mit Compose

1. Git-Paket entpacken. `.env.example` lokal als `.env` kopieren, Zugriff beschränken und eigene Werte eintragen. Für einen bestehenden Stack die Updateanleitung verwenden.
2. Die externe Adresse mit vertrauenswürdigem TLS-Zertifikat vor dem Start einrichten. Die Vorlage bindet den App-Port auf dem Docker-Host an `127.0.0.1:8080`. Ein Proxy im Container benötigt ein gemeinsames Netz mit der App.
3. Im Projektverzeichnis starten.

```sh
docker compose config --quiet
docker compose up -d --build
docker compose ps
docker compose exec -T app python -m app.integrity_audit
```

4. An der konfigurierten HTTPS-Adresse als `admin` mit dem Bootstrap-Passwort anmelden, zweiten Faktor einrichten und acht Ersatzcodes geschützt ablegen. Das Passwort anschliessend persönlich wechseln. Ein zweites persönliches Administrationskonto für die Vertretung einrichten.
5. Unter «Sicherheit» den Scannerstatus und einen freigegebenen Testupload prüfen. Eine neue Instanz enthält keine Demo-Anleitungen. Für erste Übungen eine ungefährliche Beispielaufgabe anlegen.

Die App kann bei einem Ausfall des Scanners weiterlaufen. Neue Dateien bleiben gesperrt. Der Status `/health/ready` gibt Auskunft über App und Datenbank. Er ersetzt den Test des Scanners nicht.

## Entwicklung und reproduzierbare Pakete

Die automatisierten Tests arbeiten mit eigenen Testdatenbanken. Die Voraussetzungen und Aufrufe stehen im [Testprotokoll](Testprotokoll.md). Im vollständigen Release erstellt `python tools/release.py ../dist` zwei ZIP-Dateien aus einer geprüften Dateiliste. Ein vorhandenes Zielarchiv wird nicht überschrieben. Die Git-Dateien werden anschliessend mit der Vollversion verglichen.
