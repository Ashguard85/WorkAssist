"""Keep all automated SQLite tests away from real deployment credentials/databases."""
import os
import tempfile
from pathlib import Path

_directory = tempfile.TemporaryDirectory(prefix='workassist-tests-')
os.environ['DATABASE_URL'] = 'sqlite:///' + str(Path(_directory.name) / 'test.db')
os.environ['BOOTSTRAP_PASSWORD'] = 'Test-Only-12345'
os.environ['DEMO_DATA'] = '1'
os.environ['COOKIE_SECURE'] = '0'

import pytest
@pytest.fixture(autouse=True)
def fresh_test_throttle():
    from app.main import engine, auth_attempts
    from sqlalchemy import inspect
    if inspect(engine).has_table('auth_attempts'):
        with engine.begin() as c: c.execute(auth_attempts.delete())
