"""Run versioned, transactional migrations before application bootstrap."""
from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import text


def migrate(engine):
    cfg=Config()
    cfg.set_main_option('script_location',str(Path(__file__).parent/'migrations'))
    with engine.begin() as connection:
        if engine.dialect.name=='postgresql':
            connection.execute(text('SELECT pg_advisory_xact_lock(72408201)'))
        elif engine.dialect.name=='sqlite':
            connection.exec_driver_sql('BEGIN IMMEDIATE')
        else:
            raise RuntimeError('Unsupported database dialect')
        cfg.attributes['connection']=connection
        command.upgrade(cfg,'head')
