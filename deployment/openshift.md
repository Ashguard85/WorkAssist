# OpenShift – Architekturvorgaben, noch kein Deployment

- Ein OCI-App-Image für Compose und OpenShift, nicht privilegiert; Port 8080, keine Daten im App-Container.
- `Deployment` + `Service` + `Route` (TLS), `ConfigMap` und `Secret`. Datenbank über Cluster-Service; PostgreSQL per kompatiblem Operator oder bestehender DB, nicht das Compose-Datenbankimage ungeprüft übernehmen.
- Liveness `/health/live`, Readiness `/health/ready`, Startup-Probe; `COOKIE_SECURE=1` bei HTTPS. Secrets nicht im Git ablegen.
- Restricted SCC mit beliebiger UID, `allowPrivilegeEscalation: false`, capabilities drop ALL, seccomp RuntimeDefault. Schreibbare temporäre Verzeichnisse nur wo nötig. Test mit dynamischer UID erforderlich.
- Datenbankmigrationen und einmaliges Bootstrap aus dem Startpfad in gesonderten Job verlagern, bevor mehrere Replikate starten. Session-Daten in DB. Medien V0.7 in PostgreSQL, keine zusätzliche PVC für die App nötig; bei Wachstum später S3-kompatibler lokaler Objektspeicher oder geeignete RWX-PVC.
- Restore-Test, NetworkPolicy, Ressourcenlimits, Image-Scanning, Lasttest und dokumentiertes Rollback.

- Gerätesitzungen und Code-Hashes liegen in der DB; TLS und sichere Cookies für Geräte zwingend. Additive V0.7-Bestandsgruppenmigration vor horizontaler Skalierung als einmaliger Job ausführen.
