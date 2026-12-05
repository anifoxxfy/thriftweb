"""Database engine and session management: Supabase Postgres in production, SQLite only for offline development."""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from app.config import BASE_DIR, DATABASE_URL


def _engine_settings():
    if not DATABASE_URL:
        path = BASE_DIR / "thrift_platform.db"
        return f"sqlite:///{path}", {"check_same_thread": False}
    url = DATABASE_URL
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    # The Supabase transaction pooler does not support server-side prepared statements.
    return url, {"prepare_threshold": None}


_url, _connect_args = _engine_settings()
engine = create_engine(
    _url,
    connect_args=_connect_args,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=5,
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
