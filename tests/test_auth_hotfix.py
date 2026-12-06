"""Regression: unavailable INSERT rowcount must not block login."""
from contextlib import contextmanager
from concurrent.futures import ThreadPoolExecutor
import pytest
from sqlalchemy import create_engine, MetaData, select
from fastapi import HTTPException
from app.security import throttle_table, reserve_attempt, clear_attempt

class UnknownRowcount:
    def __init__(self, result): self.result = result
    @property
    def rowcount(self): return -1
    def __getattr__(self, name): return getattr(self.result, name)

class ConnectionProxy:
    def __init__(self, conn): self.conn = conn
    def execute(self, statement):
        result = self.conn.execute(statement)
        return UnknownRowcount(result) if statement.is_insert else result

class EngineProxy:
    def __init__(self, engine):
        self.engine = engine
        self.dialect = engine.dialect
    @contextmanager
    def begin(self):
        with self.engine.begin() as conn: yield ConnectionProxy(conn)

@pytest.fixture
def db(tmp_path):
    eng = create_engine(f'sqlite:///{tmp_path / "auth.db"}')
    md = MetaData(); tab = throttle_table(md); md.create_all(eng)
    yield eng, tab, EngineProxy(eng)
    eng.dispose()

def test_first_reservation_unknown_rowcount(db):
    eng, tab, proxy = db
    reservation = reserve_attempt(proxy, tab, 'login', 'fresh', 2)
    with eng.connect() as c: assert c.execute(select(tab.c.count)).scalar_one() == 1
    clear_attempt(proxy, tab, reservation)
    with eng.connect() as c: assert c.execute(select(tab.c.count)).first() is None
    for _ in range(2): reserve_attempt(proxy, tab, 'login', 'fresh', 2, seconds=86400)
    with pytest.raises(HTTPException) as err:
        reserve_attempt(proxy, tab, 'login', 'fresh', 2, seconds=86400)
    assert err.value.status_code == 429
    with eng.connect() as c: assert c.execute(select(tab.c.count)).scalar_one() == 2

def test_parallel_reservations_unknown_rowcount(db):
    eng, tab, proxy = db
    def attempt(_):
        try:
            reserve_attempt(proxy, tab, 'login', 'same', 3, seconds=86400)
            return 200
        except HTTPException as e: return e.status_code
    with ThreadPoolExecutor(8) as pool: outcomes = list(pool.map(attempt, range(8)))
    assert outcomes.count(200) == 3 and outcomes.count(429) == 5
    with eng.connect() as c: assert c.execute(select(tab.c.count)).scalar_one() == 3
