"""Account security and business-specific controls. No secret values enter the audit log."""

import base64
import hashlib
import hmac
import io
import json
import os
import re
import secrets
import socket
import struct
import time
from pathlib import Path

import pyotp
import qrcode
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from cryptography.fernet import Fernet, InvalidToken
from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field
from sqlalchemy import select, func, update
from app import db
from app.security import reserve_attempt, clear_attempt

STAFF = ("admin", "reviewer", "editor")
MIB = 1024**2
hasher = PasswordHasher(time_cost=3, memory_cost=32768, parallelism=1)
DUMMY = hasher.hash(secrets.token_urlsafe(32))


def verify(password, stored):
    if stored.startswith("$argon2id$"):
        try:
            return hasher.verify(stored, password)
        except (InvalidHashError, VerificationError):
            return False
    try:
        salt, expected = stored.split(":")
        value = hashlib.pbkdf2_hmac(
            "sha256", password.encode(), bytes.fromhex(salt), 600000
        ).hex()
        return hmac.compare_digest(value, expected)
    except (ValueError, TypeError):
        return False


def business():
    mode = os.getenv("WA_SECURITY_MODE", "business")
    if mode not in ("business", "test"):
        raise RuntimeError("WA_SECURITY_MODE must be business or test")
    return mode == "business"


def limit(key, default):
    raw = os.getenv("WA_" + key, str(default))
    if not re.fullmatch(r"[1-9][0-9]{0,7}", raw):
        raise RuntimeError("Invalid WA_" + key)
    return int(raw)


def idle_seconds():
    return limit("IDLE_MINUTES", 30) * 60


def scanner():
    return os.getenv("WA_CLAMD_HOST", "clamav" if business() else "").strip()


def cipher():
    filename = os.getenv("WA_MFA_KEY_FILE")
    key = (
        Path(filename).read_text().strip() if filename else os.getenv("WA_MFA_KEY", "")
    )
    if not re.fullmatch("[0-9a-fA-F]{64}", key) or len(set(key.lower())) < 8:
        raise RuntimeError(
            "Set WA_MFA_KEY or WA_MFA_KEY_FILE to a persistent random 32-byte hex key"
        )
    return Fernet(base64.urlsafe_b64encode(bytes.fromhex(key)))


def validate_config():
    if business():
        from app.export_routes import public_url

        if os.getenv("COOKIE_SECURE") != "1" or not os.getenv(
            "PUBLIC_BASE_URL", ""
        ).startswith("https://"):
            raise RuntimeError(
                "Business mode requires COOKIE_SECURE=1 and PUBLIC_BASE_URL=https://..."
            )
        public_url("00000000-0000-4000-8000-000000000000")
        if os.getenv("DEMO_DATA", "0") != "0" or not scanner():
            raise RuntimeError(
                "Business mode requires DEMO_DATA=0 and an internal ClamAV scanner"
            )
        cipher()
    for key in [
        "IDLE_MINUTES",
        "GROUP_MIB",
        "STORAGE_MIB",
        "DAILY_EXPORTS",
        "EXPORT_MIB",
    ]:
        limit(key, 1)
    if limit("CLAMD_PORT", 3310) > 65535 or limit("CLAMD_TIMEOUT", 20) > 120:
        raise RuntimeError("Invalid scanner configuration")


def initialize_policy(c):
    marker = c.scalar(
        select(db.policy.c.key_check).where(db.policy.c.id == 1).with_for_update()
    )
    if marker is None and not c.scalar(
        select(db.policy.c.id).where(db.policy.c.id == 1)
    ):
        raise RuntimeError("Missing security policy. Check the database restore.")
    if marker:
        if not business():
            raise RuntimeError("Cannot open an enrolled business database in test mode")
        try:
            if cipher().decrypt(marker.encode()) != b"WorkAssist-v1":
                raise InvalidToken
        except InvalidToken:
            raise RuntimeError(
                "Wrong WA_MFA_KEY for this database. Restore the original key."
            ) from None
    elif business():
        # Pre-1.0 users must sign in again. Preserve shared device registrations.
        c.execute(
            db.sessions.delete().where(
                db.sessions.c.uid.in_(
                    select(db.users.c.id).where(db.users.c.role.in_(STAFF))
                )
            )
        )
        c.execute(db.tickets.delete())
        c.execute(
            update(db.policy)
            .where(db.policy.c.id == 1)
            .values(key_check=cipher().encrypt(b"WorkAssist-v1").decode())
        )


def check_password(value):
    n = 15 if business() else 12
    if len(value.strip()) < n or len(value) > 256 or value.startswith("CHANGE_ME_"):
        raise HTTPException(
            422, f"Bitte ein Passwort mit mindestens {n} Zeichen wählen."
        )


def session_user(core, request):
    raw = request.cookies.get("wa_session")
    if not raw:
        raise HTTPException(401, "Bitte anmelden.")
    token = core.digest(raw)
    now = int(time.time())
    s, a, u = db.sessions, db.assurance, db.users
    query = (
        select(u, a.c.seen, a.c.mfa, s.c.expires)
        .select_from(s.join(u, u.c.id == s.c.uid).outerjoin(a, a.c.token == s.c.token))
        .where(s.c.token == token, s.c.expires > now, u.c.active.is_(True))
    )
    with db.engine.begin() as c:
        data = c.execute(query).mappings().first()
        if not data:
            raise HTTPException(401, "Bitte anmelden.")
        if data["role"] in STAFF:
            if business() and not data["mfa"]:
                raise HTTPException(401, "Bitte erneut anmelden.")
            if data["seen"] is not None:
                if now - data["seen"] >= idle_seconds():
                    raise HTTPException(401, "Die Sitzung ist abgelaufen.")
                if now - data["seen"] >= 30:
                    c.execute(
                        update(a)
                        .where(a.c.token == token, a.c.seen < now)
                        .values(seen=now)
                    )
                last = now if now - data["seen"] >= 30 else data["seen"]
                request.state.remaining = (
                    min(data["expires"], last + idle_seconds()) - now
                )
        return {k.name: data[k.name] for k in u.columns}


def end_sessions(c, uid):
    c.execute(db.sessions.delete().where(db.sessions.c.uid == uid))
    c.execute(db.tickets.delete().where(db.tickets.c.uid == uid))


def secure():
    return os.getenv("COOKIE_SECURE", "0") == "1"


def drop_ticket_cookie(response):
    response.delete_cookie(
        "wa_pending",
        path="/api/v1/security",
        httponly=True,
        samesite="strict",
        secure=secure(),
    )


def begin_session(core, c, u, request, response, mfa):
    now = int(time.time())
    c.execute(db.sessions.delete().where(db.sessions.c.expires <= now))
    if request.cookies.get("wa_session"):
        c.execute(
            db.sessions.delete().where(
                db.sessions.c.token == core.digest(request.cookies["wa_session"])
            )
        )
    token = secrets.token_urlsafe(32)
    digest = core.digest(token)
    c.execute(
        db.sessions.insert().values(token=digest, uid=u["id"], expires=now + 28800)
    )
    c.execute(db.assurance.insert().values(token=digest, seen=now, mfa=mfa))
    response.set_cookie(
        "wa_session",
        token,
        httponly=True,
        samesite="strict",
        secure=secure(),
        max_age=28800,
    )
    if u["role"] in STAFF:
        request.state.remaining = min(28800, idle_seconds())
    if mfa:
        drop_ticket_cookie(response)
    core.event(c, u["id"], "login_mfa" if mfa else "login", u["id"])


def locked_user(c, uid):
    return (
        c.execute(select(db.users).where(db.users.c.id == uid).with_for_update())
        .mappings()
        .first()
    )


def pending(core, c, u, response, kind):
    now = int(time.time())
    c.execute(db.tickets.delete().where(db.tickets.c.expires <= now))
    token = secrets.token_urlsafe(32)
    reply = {"step": "mfa"}
    encrypted = None
    if kind in ("setup", "replace"):
        key = pyotp.random_base32()
        encrypted = cipher().encrypt(key.encode()).decode()
        uri = pyotp.TOTP(key).provisioning_uri(
            name=u["username"], issuer_name="WorkAssist"
        )
        stream = io.BytesIO()
        qrcode.make(uri, box_size=6, border=4).save(stream, format="PNG")
        reply = {
            "step": "setup",
            "secret": key,
            "qr": base64.b64encode(stream.getvalue()).decode(),
        }
    c.execute(
        db.tickets.insert().values(
            token=core.digest(token),
            uid=u["id"],
            kind=kind,
            secret=encrypted,
            expires=now + 300,
        )
    )
    response.set_cookie(
        "wa_pending",
        token,
        path="/api/v1/security",
        max_age=300,
        httponly=True,
        secure=secure(),
        samesite="strict",
    )
    response.status_code = 202
    return reply


def login(core, p, response, request):
    source = request.client.host if request.client else "unknown"
    src = reserve_attempt(db.engine, db.auth_attempts, "login-source", source, 120)
    res = reserve_attempt(
        db.engine, db.auth_attempts, "login-account", p.username.strip().casefold(), 10
    )
    with db.engine.connect() as c:
        u = core.row(c, db.users, db.users.c.username == p.username.strip())
    ok = verify(p.password, u["password"] if u else DUMMY)
    replacement = (
        hasher.hash(p.password)
        if ok and u and not u["password"].startswith("$argon2id$")
        else None
    )
    with core.lifecycle_write() as c:
        fresh = locked_user(c, u["id"]) if ok and u else None
        if (
            not fresh
            or not fresh["active"]
            or fresh["password"] != u["password"]
            or core.row(c, db.devices, db.devices.c.user_id == u["id"])
        ):
            core.event(c, "anonymous", "login_failed", u["id"] if u else "unknown")
            reply = None
        else:
            if replacement:
                c.execute(
                    update(db.users)
                    .where(db.users.c.id == u["id"])
                    .values(password=replacement)
                )
            if business() and fresh["role"] in STAFF:
                exists = c.scalar(
                    select(db.factors.c.uid).where(db.factors.c.uid == fresh["id"])
                )
                # No signed-in principal is carried through a second-factor challenge.
                if request.cookies.get("wa_session"):
                    c.execute(
                        db.sessions.delete().where(
                            db.sessions.c.token
                            == core.digest(request.cookies["wa_session"])
                        )
                    )
                    response.delete_cookie(
                        "wa_session", secure=secure(), httponly=True, samesite="strict"
                    )
                reply = pending(
                    core, c, fresh, response, "verify" if exists else "setup"
                )
            else:
                begin_session(core, c, fresh, request, response, False)
                reply = {}
    if reply is None:
        raise HTTPException(401, "Anmeldung nicht möglich.")
    for r in (src, res):
        clear_attempt(db.engine, db.auth_attempts, r)
    return reply or core.userout(fresh)


def otp_step(secret, code, last):
    if not re.fullmatch(r"[0-9]{6}", code):
        return None
    otp = pyotp.TOTP(cipher().decrypt(secret.encode()).decode())
    current = int(time.time()) // otp.interval
    for step in (current, current - 1, current + 1):
        if step > last and otp.verify(code, for_time=step * otp.interval):
            return step
    return None


def backup_hash(code):
    return hashlib.sha256(code.strip().replace("-", "").upper().encode()).hexdigest()


class Proof(BaseModel):
    code: str = Field(min_length=1, max_length=90)


class Reset(Proof):
    new_password: str = Field(min_length=12, max_length=256)


class Reauth(BaseModel):
    password: str = Field(min_length=1, max_length=256)


def confirm(core, p, request, response):
    key = core.digest(request.cookies.get("wa_pending", ""))
    t, f = db.tickets, db.factors
    error = HTTPException(
        422,
        "Code ungültig, bereits verwendet oder abgelaufen. Bitte prüfe den Code oder melde dich neu an.",
    )
    with db.engine.connect() as c:
        uid = c.scalar(
            select(t.c.uid).where(
                t.c.token == key,
                t.c.kind.in_(["setup", "replace", "verify"]),
                t.c.expires > int(time.time()),
            )
        )
    if not uid:
        raise error
    attempt = reserve_attempt(db.engine, db.auth_attempts, "mfa-account", uid, 6)
    code = p.code.strip()
    result = None
    codes = []
    with core.lifecycle_write() as c:
        u = locked_user(c, uid)
        ticket = core.row(
            c,
            t,
            (t.c.token == key) & (t.c.uid == uid) & (t.c.expires > int(time.time())),
        )
        if (
            not u
            or not u["active"]
            or not ticket
            or not business()
            or u["role"] not in STAFF
        ):
            raise error
        factor = core.row(c, f, f.c.uid == uid)
        if ticket["kind"] == "verify" and factor:
            step = otp_step(factor["secret"], code, factor["last_step"])
            if step is not None:
                c.execute(update(f).where(f.c.uid == uid).values(last_step=step))
                result = "login"
            elif len(code) > 12:
                hashes = json.loads(factor["recovery"])
                match = next(
                    (v for v in hashes if hmac.compare_digest(v, backup_hash(code))),
                    None,
                )
                if match:
                    hashes.remove(match)
                    c.execute(
                        update(f)
                        .where(f.c.uid == uid)
                        .values(recovery=json.dumps(hashes))
                    )
                    end_sessions(c, uid)
                    core.event(c, uid, "recovery_used", uid)
                    result = pending(core, c, u, response, "replace")
        elif (ticket["kind"] == "setup" and not factor) or (
            ticket["kind"] == "replace" and factor
        ):
            step = otp_step(ticket["secret"], code, -1)
            if step is not None:
                codes = [
                    "-".join([secrets.token_hex(4).upper() for _ in range(4)])
                    for _ in range(8)
                ]
                end_sessions(c, uid)
                c.execute(f.delete().where(f.c.uid == uid))
                c.execute(
                    f.insert().values(
                        uid=uid,
                        secret=ticket["secret"],
                        last_step=step,
                        recovery=json.dumps([backup_hash(v) for v in codes]),
                    )
                )
                core.event(
                    c, uid, "mfa_activated" if not factor else "mfa_replaced", uid
                )
                result = "login"
        if result == "login":
            c.execute(t.delete().where(t.c.token == key))
            begin_session(core, c, u, request, response, True)
        elif not result:
            core.event(c, uid, "mfa_failed", uid)
    if not result:
        raise error
    clear_attempt(db.engine, db.auth_attempts, attempt)
    if result != "login":
        return result
    return {"account": core.userout(u), "recovery_codes": codes}


def scanner_request(data=None):
    """Only a complete, exact clamd clean response permits storage."""
    seconds = limit("CLAMD_TIMEOUT", 20)
    if data is None:
        seconds = min(3, seconds)
    end = time.monotonic() + seconds
    with socket.create_connection(
        (scanner(), limit("CLAMD_PORT", 3310)), timeout=seconds
    ) as sock:

        def remaining():
            timeout = end - time.monotonic()
            if timeout <= 0:
                raise TimeoutError
            sock.settimeout(timeout)

        remaining()
        if data is None:
            sock.sendall(b"zPING\0")
        else:
            sock.sendall(b"zINSTREAM\0")
            for offset in range(0, len(data), 65536):
                remaining()
                part = data[offset : offset + 65536]
                sock.sendall(struct.pack("!I", len(part)) + part)
            sock.sendall(b"\0\0\0\0")
        reply = b""
        while b"\x00" not in reply and len(reply) < 4096:
            remaining()
            segment = sock.recv(1024)
            if not segment:
                break
            reply += segment
        return reply


def scan(data):
    if not scanner() and not business():
        return
    try:
        result = scanner_request(data)
        if result == b"stream: OK\0":
            return
        if result.endswith(b" FOUND\0"):
            raise HTTPException(422, "Die Sicherheitsprüfung hat die Datei abgelehnt.")
    except OSError:
        pass
    raise HTTPException(
        503,
        "Dateiprüfung nicht verfügbar oder unvollständig. Es wurde nichts gespeichert.",
    )


def check_space(c, group, size):
    # Serialize checking and writing across processes. SQLite callers use BEGIN IMMEDIATE.
    c.execute(select(db.policy.c.id).where(db.policy.c.id == 1).with_for_update())
    a, g = db.assets, db.media_scopes
    total = c.scalar(select(func.sum(a.c.size))) or 0
    group_total = (
        c.scalar(
            select(func.sum(a.c.size))
            .join(g, a.c.id == g.c.asset_id)
            .where(g.c.group_id == group)
        )
        or 0
    )
    if (
        total + size > limit("STORAGE_MIB", 10240) * MIB
        or group_total + size > limit("GROUP_MIB", 2048) * MIB
    ):
        raise HTTPException(
            413, "Speichergrenze erreicht. Bitte wende dich an die Administration."
        )


def check_daily_exports(c, core, u):
    a = db.audit
    used = c.scalar(
        select(func.count())
        .select_from(a)
        .where(
            a.c.actor == u["id"],
            a.c.at >= core.now()[:10],
            a.c.action.in_(["export_pdf", "export_qr", "export_zip"]),
        )
    )
    if used >= limit("DAILY_EXPORTS", 100):
        raise HTTPException(
            429,
            "Tagesgrenze für Exporte erreicht. Der Zähler wird um 00.00 Uhr UTC zurückgesetzt.",
        )


def export_check(core, u, request, version, instruction, kind, size):
    if size > limit("EXPORT_MIB", 128) * MIB:
        raise HTTPException(
            413, "Die Datei überschreitet die konfigurierte Exportgrenze."
        )
    with core.lifecycle_write() as c:
        fresh = locked_user(c, u["id"])
        if not fresh or not fresh["active"]:
            raise HTTPException(403, "Konto nicht verfügbar.")
        if not c.scalar(
            select(db.sessions.c.token).where(
                db.sessions.c.uid == u["id"],
                db.sessions.c.token
                == core.digest(request.cookies.get("wa_session", "")),
                db.sessions.c.expires > int(time.time()),
            )
        ):
            raise HTTPException(401, "Bitte erneut anmelden.")
        core.check_scope(c, fresh, instruction)
        check_daily_exports(c, core, u)
        core.event(c, u["id"], "export_" + kind, str(version))


def issue_reset(core, c, uid, actor):
    code = secrets.token_urlsafe(32)
    end_sessions(c, uid)
    c.execute(
        db.tickets.insert().values(
            token=core.digest(code),
            uid=uid,
            kind="reset",
            expires=int(time.time()) + 900,
        )
    )
    core.event(c, actor, "reset_issued", uid)
    return code


def redeem(core, p, request):
    check_password(p.new_password)
    source = request.client.host if request.client else "unknown"
    res = reserve_attempt(db.engine, db.auth_attempts, "reset-source", source, 20)
    code = core.digest(p.code.strip())
    t = db.tickets
    valid = (
        (t.c.token == code) & (t.c.kind == "reset") & (t.c.expires > int(time.time()))
    )
    with db.engine.connect() as c:
        uid = c.scalar(select(t.c.uid).where(valid))
        old = (
            c.scalar(select(db.users.c.password).where(db.users.c.id == uid))
            if uid
            else None
        )
    error = HTTPException(422, "Zurücksetzcode ungültig oder abgelaufen.")
    if not old:
        raise error
    if verify(p.new_password, old):
        raise HTTPException(422, "Wähle ein anderes Passwort.")
    new = hasher.hash(p.new_password)
    with core.lifecycle_write() as c:
        u = locked_user(c, uid)
        if (
            not u
            or not u["active"]
            or u["password"] != old
            or core.row(c, db.devices, db.devices.c.user_id == uid)
        ):
            raise error
        if (
            c.scalar(
                t.delete()
                .where(
                    t.c.token == code,
                    t.c.uid == uid,
                    t.c.kind == "reset",
                    t.c.expires > int(time.time()),
                )
                .returning(t.c.uid)
            )
            != uid
        ):
            raise error
        c.execute(update(db.users).where(db.users.c.id == uid).values(password=new))
        end_sessions(c, uid)
        core.event(c, uid, "password_reset", uid)
    clear_attempt(db.engine, db.auth_attempts, res)
    return {"ok": True}


def security_view(core):
    s, f, a, t = db.sessions, db.factors, db.assurance, db.audit
    now = int(time.time())
    with db.engine.connect() as c:
        accounts = (
            c.execute(
                select(
                    db.users.c.id,
                    db.users.c.username,
                    db.users.c.role,
                    db.users.c.active,
                )
            )
            .mappings()
            .all()
        )
        devs = dict(c.execute(select(db.devices.c.user_id, db.devices.c.name)).all())
        names = {u["id"]: devs.get(u["id"], u["username"]) for u in accounts}
        enrolled = set(c.execute(select(f.c.uid)).scalars())
        active = c.execute(
            select(s.c.uid, a.c.seen)
            .outerjoin(a, s.c.token == a.c.token)
            .where(s.c.expires > now)
        ).all()
        counts = {}
        staff = {u["id"] for u in accounts if u["role"] in STAFF}
        for user, seen in active:
            if user in staff and seen is not None and now - seen >= idle_seconds():
                continue
            counts[user] = counts.get(user, 0) + 1
        rows = [
            dict(
                id=u["id"],
                name=names[u["id"]],
                role=u["role"],
                active=u["active"],
                sessions=counts.get(u["id"], 0),
                enrolled=u["id"] in enrolled,
                required=business() and u["role"] in STAFF,
            )
            for u in accounts
            if u["id"] not in devs
        ]
        total = c.scalar(select(func.sum(db.assets.c.size))) or 0
        groups = c.execute(
            select(db.media_scopes.c.group_id, func.sum(db.assets.c.size))
            .join(db.assets, db.assets.c.id == db.media_scopes.c.asset_id)
            .group_by(db.media_scopes.c.group_id)
        ).all()
        usage = dict(groups)
        storage = [
            {
                "name": " · ".join([g["name"], g["department"], g["site_name"]]),
                "bytes": usage.get(g["id"], 0),
            }
            for g in core.group_list(c)
        ]
        history = [
            dict(
                at=e.at,
                action=e.action,
                actor=names.get(e.actor, e.actor),
                target=names.get(e.target, e.target),
            )
            for e in c.execute(select(t).order_by(t.c.at.desc(), t.c.id).limit(100))
        ]
    scan_status = "disabled"
    if scanner():
        try:
            scan_status = "ok" if scanner_request() == b"PONG\0" else "offline"
        except OSError:
            scan_status = "offline"
    return dict(
        mode="business" if business() else "test",
        accounts=sorted(rows, key=lambda row: row["name"].casefold()),
        idle=idle_seconds() // 60,
        scanner=scan_status,
        storage=storage,
        total=total,
        capacity=limit("STORAGE_MIB", 10240) * MIB,
        group_capacity=limit("GROUP_MIB", 2048) * MIB,
        export_mib=limit("EXPORT_MIB", 128),
        daily=limit("DAILY_EXPORTS", 100),
        events=history,
    )


def register(app, core):
    routes = APIRouter(prefix="/api/v1/security", tags=["Sicherheit"])
    admin = core.require("admin")

    @routes.post("/confirm")
    def complete_login(p: Proof, request: Request, response: Response):
        return confirm(core, p, request, response)

    @routes.post("/cancel")
    def cancel(request: Request, response: Response):
        key = core.digest(request.cookies.get("wa_pending", ""))
        with core.lifecycle_write() as c:
            c.execute(
                db.tickets.delete().where(
                    db.tickets.c.token == key, db.tickets.c.kind != "reset"
                )
            )
        drop_ticket_cookie(response)
        return {"ok": True}

    @routes.post("/reset")
    def reset(p: Reset, request: Request):
        return redeem(core, p, request)

    @routes.get("/overview")
    def status(u=Depends(admin)):
        return security_view(core)

    @routes.post("/accounts/{target}/{action}")
    def control(
        target: str, action: str, p: Reauth, request: Request, u=Depends(admin)
    ):
        if target == u["id"] or action not in ("reset", "revoke"):
            raise HTTPException(403, "Bitte ein anderes persönliches Konto wählen.")
        reservation = reserve_attempt(
            db.engine, db.auth_attempts, "admin-action", u["id"], 6
        )
        if not verify(p.password, u["password"]):
            raise HTTPException(422, "Bitte bestätige dein eigenes Passwort.")
        with core.lifecycle_write() as c:
            accounts = {key: locked_user(c, key) for key in sorted([u["id"], target])}
            actor = accounts[u["id"]]
            q = select(db.sessions.c.token).where(
                db.sessions.c.uid == u["id"],
                db.sessions.c.token
                == core.digest(request.cookies.get("wa_session", "")),
                db.sessions.c.expires > int(time.time()),
            )
            if (
                not actor
                or not actor["active"]
                or actor["password"] != u["password"]
                or not c.scalar(q)
            ):
                raise HTTPException(401, "Bitte erneut anmelden.")
            account = accounts[target]
            if (
                not account
                or not account["active"]
                or core.row(c, db.devices, db.devices.c.user_id == target)
            ):
                raise HTTPException(404, "Konto nicht verfügbar.")
            if action == "reset":
                result = {
                    "code": issue_reset(core, c, target, u["id"]),
                    "expires_in": 900,
                }
            else:
                end_sessions(c, target)
                core.event(c, u["id"], "sessions_revoked", target)
                result = {"ok": True}
        clear_attempt(db.engine, db.auth_attempts, reservation)
        return result

    app.include_router(routes)
