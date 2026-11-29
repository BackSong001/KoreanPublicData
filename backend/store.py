import os
from contextlib import contextmanager
from pathlib import Path

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env", interpolate=False)
MOCK = os.getenv("MOCK_MODE", "true").lower() == "true"
(ROOT / ".runtime").mkdir(exist_ok=True)
url = (
    "sqlite:///" + str(ROOT / ".runtime" / os.getenv("MOCK_DATABASE", "demo.sqlite"))
    if MOCK
    else os.environ["DATABASE_URL"].replace("postgresql://", "postgresql+psycopg://", 1)
)
engine = create_engine(url, pool_pre_ping=True)


@contextmanager
def db():
    with engine.begin() as conn:
        if not MOCK:
            conn.execute(text("SET LOCAL search_path TO problemradar, pg_catalog"))
        yield lambda sql, **params: conn.execute(text(sql), params)


def migrate():
    with engine.begin() as c:
        if not MOCK:
            c.execute(text("CREATE SCHEMA IF NOT EXISTS problemradar"))
            c.execute(
                text(
                    "REVOKE ALL ON SCHEMA problemradar FROM PUBLIC, anon, authenticated"
                )
            )
            c.execute(text("SET LOCAL search_path TO problemradar, pg_catalog"))
        for stmt in (ROOT / "migrations/001.sql").read_text().split(";"):
            if stmt.strip():
                c.execute(text(stmt))
        if not MOCK:
            for table in ("documents", "ideas", "saved", "jobs", "owner_account"):
                c.execute(text(f"ALTER TABLE {table} ENABLE ROW LEVEL SECURITY"))
