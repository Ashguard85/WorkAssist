# WorkAssist 1.0.0 in Portainer

**Für die Aktualisierung von 0.9.1** · 27. Dezember 2026

Das Update ändert die Anmeldung und erweitert die Datenbank. Der erste Start erfolgt mit einer separaten Wiederherstellung und einer eigenen Testadresse. Diese Anleitung beschreibt die Umstellung eines vorhandenen Stacks. Der bisherige Git-Zweig, die Adressen und das Volume hängen von deiner Installation ab.

## 1 · Vorbereiten

- Bestehende Stack-Definition, Git-Commit oder Image-Digest, Variablen, PostgreSQL-Verbindung und **tatsächlich gemountetes Volume** festhalten. Bei bestehenden Installationen weder `DB_PASSWORD` noch den Datenbanknamen oder das Mount-Ziel durch Vorlagenwerte ersetzen.
- Datenbank einschliesslich Medien sichern. Die Wiederherstellung in einer getrennten Instanz nachweisen. In der Testkopie keine produktiven Geräte oder Benutzer bedienen. Für die Umstellung ein Wartungsfenster mit Schreibstopp und einer letzten Sicherung vorsehen.
- Alte Testkonten deaktivieren und bekannte oder gemeinsam genutzte Kennwörter ersetzen. `DEMO_DATA=0` verhindert eine neue Demo-Befüllung. Bereits vorhandene Konten bleiben erhalten. Die erste MFA-Einrichtung vertraut dem bestehenden Passwort. Die Aktivierung der geschützten Rollen deshalb begleitet durchführen.
- Funktionierende HTTPS-Adresse, Zertifikat auf den Zielgeräten, Uhrzeit von Server und Authenticator sowie ein zweites Administrationskonto prüfen. Für ein lokales Netz kann ein intern auflösbarer HTTPS-Name verwendet werden. Ein reiner HTTP-Aufruf über eine LAN-IP ist im Geschäftsbetrieb für die Anmeldung ungeeignet.

## 2 · Den Schlüssel anlegen

Auf einem vertrauenswürdigen System **einmal je eigenständiger Installation** ausführen.

```sh
openssl rand -hex 32
```

Das Ergebnis sind 64 Hex-Zeichen. Den Wert im geschützten Secret-Speicher sichern und getrennt von Datenbank und Backups aufbewahren. Für jeden Neustart, jedes Update und jede Wiederherstellung einer bereits eingerichteten 1.0-Datenbank wird **derselbe Schlüssel** benötigt. Ein verlorener Schlüssel lässt sich aus dem Datenbankdump nicht wiederherstellen. Er gehört weder ins Repository noch in Screenshots oder Protokolle.

## 3 · Git und Stack aktualisieren

1. `WorkAssist_V100_Git_Deploy.zip` lokal entpacken. Den Inhalt einschliesslich `.dockerignore`, `.gitignore` und `.env.example` in das bisherige Git-Build-Verzeichnis übernehmen. Die Datei `Dockerfile` liegt direkt darin. Weder die echte `.env` noch das vollständige Release hochladen.
2. In Portainer die bestehende App auf den neuen Git-Commit bzw. das daraus gebaute Image umstellen. Die bestehende `build.context`-URL im Webeditor beibehalten und auf den vorgesehenen Stand verweisen. `build: .` der mitgelieferten Vorlage setzt ein ausgechecktes Repository als Kontext voraus.
3. In einem Webeditor-Stack die folgenden Werte **in den bestehenden App-Dienst** übernehmen. Variablen in Portainer einzutragen genügt nur, wenn der Dienst sie auch als Umgebung erhält. Das Beispiel zeigt den Ausschnitt für eine Umgebung mit geschützter Schlüsselvariable. Die vorhandenen Angaben zu `DATABASE_URL` und `BOOTSTRAP_PASSWORD` bleiben bestehen.

```yaml
    environment:
      WA_SECURITY_MODE: "business"
      PUBLIC_BASE_URL: "${PUBLIC_BASE_URL}"
      COOKIE_SECURE: "1"
      DEMO_DATA: "0"
      WA_MFA_KEY: "${WA_MFA_KEY}"
      WA_CLAMD_HOST: "clamav"
      WA_CLAMD_PORT: "3310"
      WA_CLAMD_TIMEOUT: "20"
      WA_IDLE_MINUTES: "30"
      WA_STORAGE_MIB: "10240"
      WA_GROUP_MIB: "2048"
      WA_EXPORT_MIB: "128"
      WA_DAILY_EXPORTS: "100"
```

`PUBLIC_BASE_URL` ist die effektive externe HTTPS-Adresse mit optionaler Portnummer und ohne Unterpfad. Bei einer Neuinstallation ein separates URL-taugliches `DB_PASSWORD` sowie ein eindeutiges `BOOTSTRAP_PASSWORD` mit mindestens 15 Zeichen verwenden. Das Bootstrap-Passwort erstellt ausschliesslich den ersten Admin in einer leeren Datenbank.

**Alternative Schlüsseldatei** · Die Schlüsseldatei geschützt und nur lesbar in den App-Container einhängen. Der Containerbenutzer 10001 muss sie lesen können. `WA_MFA_KEY_FILE=/run/secrets/wa_mfa_key` setzen und `WA_MFA_KEY` leer lassen. Die Datei hat Vorrang. Eine blosse Pfadangabe erstellt keinen Mount.

## 4 · ClamAV hinzufügen

Im bestehenden Stack den Dienst `clamav` sowie das Netzwerk `scanner` und das Volume `clamav_signatures` aus der mitgelieferten `compose.yaml` ergänzen. Der App-Dienst benötigt zusätzlich zu seinen bisherigen Netzwerken das Netzwerk `scanner`. Bei dieser Vorlage bleibt die Datenbank im Netz `default`. Bereits benannte Netzwerke bleiben bestehen.

```yaml
services:
  app:
    # Diesen Abschnitt mit der bestehenden Netzwerkliste der App zusammenführen.
    networks:
      - default
      - scanner
  clamav:
    image: clamav/clamav:stable
    restart: unless-stopped
    networks:
      - scanner
    volumes:
      - clamav_signatures:/var/lib/clamav
networks:
  scanner:
volumes:
  clamav_signatures:
  # Alle bestehenden Volumes unverändert beibehalten.
```

Den Ausschnitt in die vorhandenen YAML-Blöcke einarbeiten. Doppelte Schlüssel wie `services` oder `volumes` vermeiden. Für TCP 3310 keine Hostfreigabe anlegen. Nur die App und der Scanner teilen das Scannernetz. Signaturaktualisierungen benötigen den dafür vorgesehenen ausgehenden Zugang. Ressourcenverbrauch und Signaturstand beobachten. Den verwendeten Image-Digest dokumentieren. Ein eigener interner ClamAV-Dienst ist über `WA_CLAMD_HOST` und `WA_CLAMD_PORT` konfigurierbar.

## 5 · Start und Abnahme

1. Erst die Datenbankkopie mit 1.0.0 starten. Beim Wechsel darf keine alte App mehr auf dieselbe Datenbank schreiben. App-Image neu bauen oder gezielt das neue Image verwenden. Startprotokoll prüfen. Eine Anmeldung mit leerer Bestandsliste kann auf ein falsches Volume hinweisen. In diesem Fall anhalten und das Mount prüfen.
2. In der App-Konsole `python -m app.integrity_audit` ausführen. Alle Fehlerzähler müssen null sein. Auf dem HTTP-Dienst `/health/live` und `/health/ready` sowie über den HTTPS-Proxy die Versionsanzeige 1.0.0 prüfen.
3. Als Administrator anmelden, QR-Code der Authenticator-App hinzufügen und mit sechs Ziffern bestätigen. Acht Ersatzcodes getrennt vom Passwort sichern. Abmelden und mit einem neuen App-Code erneut anmelden. Redaktion und QM richten eigene Faktoren ein.
4. Unter «Sicherheit» den Status von ClamAV prüfen. Einen unbedenklichen Testupload, einen mit der IT abgestimmten Scanner-Test und einen Ausfall ausschliesslich in der Testkopie durchspielen. Bei Ausfall müssen Uploads gesperrt bleiben. Bestehende Dateien werden durch das Upgrade nicht nachträglich gescannt.
5. Eine vorhandene Anleitung samt Bild, Player, Gruppen, registrierten Arbeitsplatz, QR-Link und Export prüfen. Das Excel-Protokoll mit IT und QM durchgehen. Vor einer produktiven Freigabe den lokalen Restore samt Schlüssel und Authenticator erfolgreich wiederholen.

## 6 · Störungen und Rückkehr

| Beobachtung | Vorgehen |
|---|---|
| App meldet fehlenden oder falschen Schlüssel | Das zur Datenbank gehörende Original wiederherstellen. Mount, Leserechte und Dateipfad prüfen. Die Prüftabelle unverändert lassen. |
| Anmeldung springt zum Start zurück | HTTPS, tatsächliche Zieladresse und Annahme der Secure-Cookies prüfen. Bei abgelehntem App-Code die Uhrzeit vergleichen und das nächste Zeitfenster abwarten. |
| «Zu viele Anmeldeversuche» | Das angegebene Zeitfenster abwarten. App-Protokoll und die am App-Dienst sichtbare Quelladresse prüfen. Bei gemeinsamem Proxy die Weiterleitung für vertrauenswürdige Proxys gezielt einrichten. |
| Upload nicht verfügbar | Scannerstart, Signaturdownload, Ressourcen, Namensauflösung und Verbindung von der App zu ClamAV prüfen. Für den Scanner ist ein eigener Funktionstest erforderlich. |
| Letztes Admin-Passwort verloren | In einer geschützten interaktiven App-Konsole `python -m app.recovery admin` ausführen. Den echten Kontonamen verwenden und bestätigen. Der Passwortcode gilt 15 Minuten. MFA bleibt aktiv. |

**Rückkehr zu 0.9.1** · Schreibzugriffe stoppen, Zustand und seit dem Wechsel entstandene Änderungen gesondert sichern. Die letzte verifizierte 0.9.1-Sicherung in eine getrennte Datenbank wiederherstellen. Das dokumentierte alte Image und die damalige Konfiguration dagegen starten. Vor der Umschaltung Konten, Medien und Fachinhalte vergleichen. Spätere Änderungen müssen abgeglichen werden. Ein reiner Imagewechsel lässt die Migration und neue Passwort-Hashes bestehen. Die bisherige Datenbank bis zum Abschluss der Prüfung erhalten.

**Nur für isolierte Entwicklung** · Frische, ausschliesslich synthetische Datenbank, `WA_SECURITY_MODE=test`, `PUBLIC_BASE_URL=http://localhost:8080`, `COOKIE_SECURE=0`, `DEMO_DATA=1` und bei Bedarf leerer `WA_CLAMD_HOST`. Ein bereits im Geschäftsbetrieb initialisierter Datenbestand verweigert den Testmodus. Die Kennzeichnung steht in der Fusszeile.
