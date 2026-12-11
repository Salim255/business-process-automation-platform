"""Reset ONLY a dedicated browser test database, then create a synthetic admin."""

import os

from alembic import command
from alembic.config import Config
from sqlalchemy import text
from sqlalchemy.engine import make_url


def main():
    url = os.environ["TEST_DATABASE_URL"]
    if not make_url(url).database.endswith("_test"):
        raise RuntimeError("Refusing to reset a non-test database")
    os.environ["DATABASE_URL"] = url
    from app.bootstrap import bootstrap
    from app.infrastructure.database.models import Base
    from app.infrastructure.database.session import SessionLocal, engine

    command.upgrade(Config("alembic.ini"), "head")
    with engine.begin() as conn:
        conn.execute(
            text("TRUNCATE " + ", ".join('"' + t + '"' for t in Base.metadata.tables) + " CASCADE")
        )
    with SessionLocal.begin() as db:
        bootstrap(
            db, "Acme Studio", "admin@example.test", "Alex Admin", "Synthetic-browser-password-2026"
        )
    print("Synthetic browser administrator created in dedicated test database")


if __name__ == "__main__":
    main()
