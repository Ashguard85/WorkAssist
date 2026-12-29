"""Add isolated MFA state, temporary credentials, session assurance and a quota lock."""
from alembic import op
from app.db import factors, tickets, assurance, policy

revision = "100_business"
down_revision = "082_media_integrity"
branch_labels = None
depends_on = None


def upgrade():
    conn = op.get_bind()
    for table in (factors, tickets, assurance, policy):
        table.create(conn)
    conn.execute(policy.insert().values(id=1))
    op.create_index("ix_wa_audit_actor_at", "audit", ["actor", "at"])
    op.create_index("ix_wa_audit_at", "audit", ["at"])


def downgrade():
    raise RuntimeError("Restore the verified pre-upgrade backup instead")
