"""Database-backed authentication throttling, shared by all application replicas."""

import hashlib
import time
from fastapi import HTTPException
from sqlalchemy import Table, Column, String, Integer, delete
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.dialects.postgresql import insert as pg_insert


def throttle_table(metadata):
    return Table(
        "auth_attempts",
        metadata,
        Column("key", String(64), primary_key=True),
        Column("window", Integer, nullable=False),
        Column("count", Integer, nullable=False),
    )


def reserve_attempt(engine, table, kind, identity, limit, seconds=300):
    """Reserve before verifying credentials, including concurrent attempts.

    Fixed windows; never store usernames/IP addresses or credentials in clear text.
    A failed reservation rolls back. Expired counters are removed on auth traffic.
    """
    current = int(time.time()) // seconds
    key = hashlib.sha256(f"{kind}:{identity}".encode()).hexdigest()
    insert = sqlite_insert if engine.dialect.name == "sqlite" else pg_insert
    with engine.begin() as c:
        # All callers use the same five-minute windows.
        c.execute(delete(table).where(table.c.window < current - 1))
        q = insert(table).values(key=key, window=current, count=1)
        from sqlalchemy import case, or_

        q = q.on_conflict_do_update(
            index_elements=[table.c.key],
            set_={
                "window": current,
                "count": case((table.c.window == current, table.c.count + 1), else_=1),
            },
            where=or_(table.c.window != current, table.c.count < limit),
        )
        # INSERT rowcount is driver-dependent (e.g. -1 even after success).
        # RETURNING yields one row if reserved, none if the WHERE rejected it.
        if c.execute(q.returning(table.c.key)).scalar_one_or_none() is None:
            raise HTTPException(
                429,
                "Zu viele Anmeldeversuche. Bitte versuche es später erneut.",
                headers={
                    "Retry-After": str(seconds - int(time.time()) % seconds or seconds)
                },
            )
    return key, current


def clear_attempt(engine, table, reservation):
    # Do not delete newer windows, or erase attempts made concurrently with login.
    key, window = reservation
    with engine.begin() as c:
        row = (table.c.key == key) & (table.c.window == window)
        c.execute(
            table.update().where(row, table.c.count > 0).values(count=table.c.count - 1)
        )
        c.execute(table.delete().where(row, table.c.count == 0))
