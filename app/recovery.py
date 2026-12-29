"""Local, audited last-admin password recovery. There is no HTTP equivalent for self-reset."""

import argparse
import sys
from sqlalchemy import select
from app import business, db, main


def issue_admin_reset(username):
    business.validate_config()
    if not business.business():
        raise RuntimeError("Nur im Geschäftsbetrieb verfügbar.")
    with main.lifecycle_write() as c:
        if not c.scalar(select(db.policy.c.key_check).where(db.policy.c.id == 1)):
            raise RuntimeError(
                "Eine initialisierte Geschäftsdatenbank ist erforderlich."
            )
        business.initialize_policy(c)
        user = (
            c.execute(
                select(db.users)
                .where(db.users.c.username == username)
                .with_for_update()
            )
            .mappings()
            .first()
        )
        if not user or not user["active"] or user["role"] != "admin":
            raise RuntimeError("Kein aktives Administrationskonto.")
        return business.issue_reset(main, c, user["id"], "local-operator")


def run():
    parser = argparse.ArgumentParser(
        description="Einmalcode für ein Administrationskonto erstellen. MFA bleibt aktiv."
    )
    parser.add_argument("username")
    args = parser.parse_args()
    if not sys.stdin.isatty() or not sys.stdout.isatty():
        parser.error("Lokale interaktive Konsole erforderlich.")
    print("Alle Sitzungen und offenen Zurücksetzcodes des Kontos werden beendet.")
    if (
        input(
            "Zur Bestätigung den Kontonamen erneut eingeben und mit Enter bestätigen. "
        )
        != args.username
    ):
        parser.error("Vorgang abgebrochen.")
    try:
        code = issue_admin_reset(args.username)
    except RuntimeError as exc:
        parser.error(str(exc))
    print(
        "Einmaliger Zurücksetzcode für 15 Minuten. Vertraulich behandeln und Konsole danach schliessen."
    )
    print(code)


if __name__ == "__main__":
    run()
