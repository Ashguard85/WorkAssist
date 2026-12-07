"""Store checksums for legacy media and add targeted query indexes."""
from alembic import op
from sqlalchemy import select, insert
from app.db import assets, media_integrity, sessions, members, versions, hash_expression
revision='082_media_integrity'
down_revision='081_baseline'
branch_labels=None
depends_on=None

def upgrade():
    conn=op.get_bind()
    media_integrity.create(conn)
    # Hash existing bytes in the database, without copying blobs to the app.
    conn.execute(insert(media_integrity).from_select(['asset_id','sha256'],select(assets.c.id,hash_expression(conn,assets.c.data))))
    for name,cols in [('ix_wa_sessions_uid_expires',[sessions.c.uid,sessions.c.expires]),('ix_wa_sessions_expires',[sessions.c.expires]),('ix_wa_members_group',[members.c.group_id]),('ix_wa_versions_updated',[versions.c.updated])]:
        op.create_index(name,cols[0].table.name,[col.name for col in cols])

def downgrade():
    raise RuntimeError('Restore the verified pre-upgrade backup instead')
