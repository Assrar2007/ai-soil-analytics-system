"""PostgreSQL connection management (SQLAlchemy 2.x)."""
import logging
import threading

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

log = logging.getLogger("soil")


class Base(DeclarativeBase):
    pass


_engine: Engine | None = None
_SessionLocal: sessionmaker | None = None
_schema_ready = False
_lock = threading.Lock()


def configure(database_url: str) -> None:
    """(Re)create the engine. Used at start-up and by the test suite."""
    global _engine, _SessionLocal, _schema_ready
    if _engine is not None:
        _engine.dispose()
    _engine = create_engine(
        database_url,
        pool_pre_ping=True,          # detect dropped connections
        pool_size=5,
        max_overflow=5,
        connect_args={"connect_timeout": 5},  # fail fast if PostgreSQL is down
    )
    _SessionLocal = sessionmaker(bind=_engine, autoflush=False, expire_on_commit=False)
    _schema_ready = False


def get_engine() -> Engine:
    if _engine is None:
        configure(settings.database_url)
    return _engine  # type: ignore[return-value]


def ensure_schema() -> None:
    """Create tables if they do not exist. Retried on every request until it succeeds,
    so the app recovers automatically once PostgreSQL becomes reachable."""
    global _schema_ready
    if _schema_ready:
        return
    with _lock:
        if _schema_ready:
            return
        from . import models  # noqa: F401  (registers the tables)
        Base.metadata.create_all(get_engine())
        _schema_ready = True
        log.info("Database schema verified.")


def get_db():
    """FastAPI dependency that yields a session and always closes it."""
    ensure_schema()
    get_engine()
    db = _SessionLocal()  # type: ignore[misc]
    try:
        yield db
    finally:
        db.close()


def check_database() -> tuple[bool, str]:
    try:
        with get_engine().connect() as conn:
            version = conn.execute(text("SHOW server_version")).scalar()
        ensure_schema()
        return True, f"PostgreSQL {version}"
    except Exception as exc:  # report, never crash the health check
        return False, exc.__class__.__name__
