import os

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import text

url = os.environ.get("TEST_DATABASE_URL", "")
if url:
    from sqlalchemy.engine import make_url

    if not make_url(url).database.endswith("_test"):
        raise RuntimeError("TEST_DATABASE_URL database name must end in _test")
    os.environ["DATABASE_URL"] = url


@pytest.fixture
def client():
    if not url:
        pytest.skip("Set TEST_DATABASE_URL to an isolated PostgreSQL database ending in _test")
    from app.api.auth import _attempts
    from app.infrastructure.database.models import Base
    from app.infrastructure.database.session import engine
    from app.main import app

    command.upgrade(Config("alembic.ini"), "head")
    with engine.begin() as conn:
        tables = ", ".join('"' + t + '"' for t in Base.metadata.tables)
        conn.execute(text("TRUNCATE " + tables + " CASCADE"))
    _attempts.clear()
    with TestClient(app) as c:
        yield c
