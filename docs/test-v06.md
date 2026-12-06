# Testprotokoll V0.6

- `python -m pytest -q tests/test_core.py tests/test_media.py`: 4 bestanden (SQLite, temporäre DB; Bild- und WAV-Upload, erzeugtes MP4, ungültige Dateien, HTTP-Range, Rollen, Veröffentlichungsstatus, Revisionsschutz).
- `node --check app/static/app.js` und `node --check app/static/media.js`: bestanden.
- `python -m compileall -q app tests`: bestanden.
- Chromium-Smoke-Test: blockiert durch `net::ERR_BLOCKED_BY_ADMINISTRATOR` bei localhost. Browser-Medientest liegt für lokale Ausführung bei. Kamera, Mikrofon, responsive Darstellung und vollständige Barrierefreiheit sind nicht praktisch validiert.
- Docker Engine und PostgreSQL nicht verfügbar; Image-Build, Upgrade auf PostgreSQL und OpenShift-Deployment nicht ausgeführt.
- Keine Produktionsfreigabe. Sicherheits-, Last-, Backup-/Restore- und Zielgruppentests stehen aus.
