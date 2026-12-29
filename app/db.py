"""Connection setup and V0.8.1 baseline schema (keep migration definitions stable)."""

import os, hashlib
from sqlalchemy import (
    LargeBinary,
    create_engine,
    MetaData,
    Table,
    Column,
    String,
    Integer,
    Text,
    Boolean,
    UniqueConstraint,
    ForeignKey,
    event,
    func,
)
from app.security import throttle_table

DB = os.environ.get("DATABASE_URL", "sqlite:///./workassist.db")
engine = create_engine(
    DB,
    connect_args={"check_same_thread": False} if DB.startswith("sqlite") else {},
    pool_pre_ping=True,
)
md = MetaData()
auth_attempts = throttle_table(md)
users = Table(
    "users",
    md,
    Column("id", String(36), primary_key=True),
    Column("username", String(80), unique=True, nullable=False),
    Column("password", Text, nullable=False),
    Column("role", String(20), nullable=False),
    Column("active", Boolean, nullable=False, default=True),
    Column("language", String(12), nullable=False, default="simple"),
)
sessions = Table(
    "sessions",
    md,
    Column("token", String(64), primary_key=True),
    Column("uid", String(36), nullable=False),
    Column("expires", Integer, nullable=False),
)
instructions = Table(
    "instructions",
    md,
    Column("id", String(36), primary_key=True),
    Column("code", String(40), unique=True, nullable=False),
    Column("published", String(36), nullable=True),
)
versions = Table(
    "versions",
    md,
    Column("id", String(36), primary_key=True),
    Column("instruction_id", String(36), nullable=False),
    Column("number", Integer, nullable=False),
    Column("state", String(20), nullable=False),
    Column("content", Text, nullable=False),
    Column("author", String(36), nullable=False),
    Column("reviewer", String(36)),
    Column("updated", String(40), nullable=False),
    Column("revision", Integer, nullable=False, default=1),
    UniqueConstraint("instruction_id", "number"),
)
audit = Table(
    "audit",
    md,
    Column("id", String(36), primary_key=True),
    Column("actor", String(36), nullable=False),
    Column("action", String(40), nullable=False),
    Column("target", String(36), nullable=False),
    Column("at", String(40), nullable=False),
)
assets = Table(
    "media_assets",
    md,
    Column("id", String(36), primary_key=True),
    Column("title", String(200), nullable=False),
    Column("mime", String(80), nullable=False),
    Column("kind", String(10), nullable=False),
    Column("size", Integer, nullable=False),
    Column("width", Integer),
    Column("height", Integer),
    Column("data", LargeBinary, nullable=False),
    Column("author", String(36), nullable=False),
    Column("created", String(40), nullable=False),
)
# Additive V0.7 schema: existing V0.6 tables are unchanged.
sites = Table(
    "sites",
    md,
    Column("id", String(36), primary_key=True),
    Column("name", String(160), nullable=False, unique=True),
)
groups = Table(
    "workgroups",
    md,
    Column("id", String(36), primary_key=True),
    Column("site_id", String(36), nullable=False),
    Column("department", String(160), nullable=False),
    Column("name", String(160), nullable=False),
    UniqueConstraint("site_id", "department", "name"),
)
members = Table(
    "group_members",
    md,
    Column("user_id", String(36), primary_key=True),
    Column("group_id", String(36), primary_key=True),
)
scopes = Table(
    "instruction_scope",
    md,
    Column("instruction_id", String(36), primary_key=True),
    Column("group_id", String(36), nullable=False, index=True),
)
media_scopes = Table(
    "media_scope",
    md,
    Column("asset_id", String(36), primary_key=True),
    Column("group_id", String(36), nullable=False, index=True),
)
profiles = Table(
    "assist_profiles",
    md,
    Column("id", String(36), primary_key=True),
    Column("name", String(160), nullable=False, unique=True),
    Column("language", String(12), nullable=False),
    Column("size", String(12), nullable=False),
    Column("mode", String(12), nullable=False),
    Column("speech", Boolean, nullable=False),
)
profile_links = Table(
    "profile_links",
    md,
    Column("user_id", String(36), primary_key=True),
    Column("profile_id", String(36), nullable=False),
)
devices = Table(
    "workstations",
    md,
    Column("id", String(36), primary_key=True),
    Column("name", String(160), nullable=False),
    Column("user_id", String(36), nullable=False, unique=True),
    Column("code_hash", String(64), unique=True),
    Column("code_expires", Integer),
    Column("registered", Boolean, nullable=False, default=False),
)
catalog = Table(
    "resource_catalog",
    md,
    Column("id", String(36), primary_key=True),
    Column(
        "group_id", String(36), ForeignKey("workgroups.id"), nullable=False, index=True
    ),
    Column("kind", String(12), nullable=False),
    Column("name", String(160), nullable=False),
    Column("unit", String(40), nullable=False),
    Column("reference", String(80), nullable=False),
    Column("active", Boolean, nullable=False),
    UniqueConstraint("group_id", "kind", "name"),
)

BASELINE_TABLES = tuple(md.tables.values())
media_integrity = Table(
    "media_integrity",
    md,
    Column(
        "asset_id",
        String(36),
        ForeignKey("media_assets.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("sha256", String(64), nullable=False),
)

if engine.dialect.name == "sqlite":

    @event.listens_for(engine, "connect")
    def sqlite_hash(connection, _):
        connection.execute("PRAGMA foreign_keys=ON")
        connection.create_function(
            "wa_sha256",
            1,
            lambda b: hashlib.sha256(b).hexdigest() if b is not None else None,
            deterministic=True,
        )


def hash_expression(c, column):
    if c.dialect.name == "postgresql":
        return func.encode(func.sha256(column), "hex")
    if c.dialect.name == "sqlite":
        return func.wa_sha256(column)
    raise RuntimeError("Unsupported database dialect")


# Security data is kept separately from legacy users and media. Never include
# any of these tables in version exports or general account lists.
factors = Table(
    "auth_factors",
    md,
    Column(
        "uid", String(36), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    ),
    Column("secret", Text, nullable=False),
    Column("last_step", Integer, nullable=False),
    Column("recovery", Text, nullable=False),
)
tickets = Table(
    "auth_tickets",
    md,
    Column("token", String(64), primary_key=True),
    Column(
        "uid",
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    ),
    Column("kind", String(16), nullable=False),
    Column("expires", Integer, nullable=False, index=True),
    Column("secret", Text),
)
assurance = Table(
    "session_assurance",
    md,
    Column(
        "token",
        String(64),
        ForeignKey("sessions.token", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column("seen", Integer, nullable=False),
    Column("mfa", Boolean, nullable=False),
)
policy = Table(
    "security_policy",
    md,
    Column("id", Integer, primary_key=True),
    Column("key_check", Text),
)
