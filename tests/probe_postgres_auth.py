"""Run inside the app container. Uses only a temporary table; no account data."""
import os
from sqlalchemy import create_engine, text

engine = create_engine(os.environ['DATABASE_URL'])
assert engine.dialect.name == 'postgresql', 'PostgreSQL erforderlich'
with engine.connect() as c:
    tx = c.begin()
    try:
        c.execute(text('CREATE TEMP TABLE wa_auth_probe (key text PRIMARY KEY, count integer NOT NULL) ON COMMIT DROP'))
        # Match application's Core Insert rather than using text for the old rowcount.
        from sqlalchemy import MetaData, Table, Column, String, Integer
        from sqlalchemy.dialects.postgresql import insert
        tab=Table('wa_auth_probe', MetaData(), Column('key',String,primary_key=True),Column('count',Integer))
        q=insert(tab).values(key='probe',count=1).on_conflict_do_update(index_elements=[tab.c.key],set_={'count':tab.c.count+1},where=tab.c.count<2)
        r=c.execute(q)
        print('Bisheriger INSERT rowcount:',r.rowcount)
        assert c.execute(q.returning(tab.c.key)).scalar_one_or_none()=='probe'
        assert c.execute(q.returning(tab.c.key)).scalar_one_or_none() is None
        print('RETURNING: Reservierung und Sperrgrenze korrekt')
    finally:
        tx.rollback()
engine.dispose()
