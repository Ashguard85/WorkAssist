"""Adopt the existing V0.8.1 schema; create missing baseline tables on fresh/older installs."""
from alembic import op
from sqlalchemy import inspect
from app.db import BASELINE_TABLES, md
revision='081_baseline'
down_revision=None
branch_labels=None
depends_on=None

def upgrade():
    conn=op.get_bind()
    inspector=inspect(conn)
    for table in BASELINE_TABLES:
        if inspector.has_table(table.name):
            actual={col['name'] for col in inspector.get_columns(table.name)}
            missing=set(table.c.keys())-actual
            if missing:
                raise RuntimeError(f'Baseline table {table.name}: missing columns {sorted(missing)}; restore/check schema before upgrade')
    md.create_all(conn,tables=BASELINE_TABLES,checkfirst=True)

def downgrade():
    raise RuntimeError('Use a verified backup; destructive baseline downgrade is not supported')
