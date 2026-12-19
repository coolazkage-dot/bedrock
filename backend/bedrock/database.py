"""Database engine, including optional fail-closed SQLCipher encryption for SQLite."""
from sqlalchemy import create_engine, event, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from . import models  # noqa: F401
from .accounts import models as account_models  # noqa: F401
from .ai import models as ai_models  # noqa: F401
from .base import Base
from .config import DB_ENCRYPTION_KEY, DB_ENCRYPTION_MODE, DB_URL
from .designs import models as design_models  # noqa: F401
from .estimation import models as estimation_models  # noqa: F401
from .land import models as land_models  # noqa: F401


def _sqlcipher_engine(url: str, key: str):
    """Build an encrypted SQLite engine. Missing SQLCipher never falls back to plaintext."""
    try:
        from sqlcipher3 import dbapi2 as sqlcipher
    except ImportError as exc:
        raise RuntimeError(
            "SQLCipher is enabled but its driver is missing. Install backend requirements; "
            "refusing to open an unencrypted SQLite database."
        ) from exc

    database_path = make_url(url).database or ":memory:"
    escaped_key = key.replace("'", "''")

    def connect_encrypted():
        connection = sqlcipher.connect(database_path, check_same_thread=False)
        try:
            connection.execute(f"PRAGMA key = '{escaped_key}'")
            connection.execute("PRAGMA cipher_memory_security = ON")
            version = connection.execute("PRAGMA cipher_version").fetchone()
            if not version or not version[0]:
                raise RuntimeError("The installed SQLite driver does not provide SQLCipher encryption.")
            # Force an encrypted-page read now so a wrong key fails during startup,
            # rather than later during an unrelated request.
            connection.execute("SELECT count(*) FROM sqlite_master").fetchone()
            return connection
        except Exception:
            connection.close()
            raise

    return create_engine(url, creator=connect_encrypted, module=sqlcipher, pool_pre_ping=True)


def make_engine(url=DB_URL, encryption_mode=DB_ENCRYPTION_MODE, encryption_key=DB_ENCRYPTION_KEY):
    if encryption_mode == "sqlcipher":
        if not url.startswith("sqlite"):
            raise RuntimeError("SQLCipher can only encrypt SQLite databases.")
        if len(encryption_key or "") < 32:
            raise RuntimeError("A SQLCipher key of at least 32 characters is required.")
        engine = _sqlcipher_engine(url, encryption_key)
    elif encryption_mode == "off":
        connect_args = {"check_same_thread": False, "timeout": 30} if url.startswith("sqlite") else {}
        if url.startswith("postgresql"):
            engine = create_engine(
                url, pool_pre_ping=True, pool_size=5, max_overflow=5,
                pool_recycle=1800, connect_args={"connect_timeout": 10, "sslmode": "require"},
            )
        else:
            engine = create_engine(url, connect_args=connect_args, pool_pre_ping=True)
    else:
        raise RuntimeError("Unsupported database encryption mode.")

    @event.listens_for(engine, "connect")
    def _enable_foreign_keys(dbapi_connection, _connection_record):
        if url.startswith("sqlite"):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()

    from .supply import models as supply_models  # noqa: F401
    # The current project uses create_all plus additive migrations. The Render
    # blueprint runs a single instance; move to Alembic before multi-instance
    # deployments or non-additive schema changes.
    Base.metadata.create_all(engine)
    from .migrate import apply_additive_migrations
    apply_additive_migrations(engine)
    return engine


def check_database(engine_instance= None):
    """Small readiness probe; verifies the configured database accepts queries."""
    target = engine_instance or engine
    with target.connect() as connection:
        connection.execute(text("SELECT 1"))
    return True


engine = make_engine()
SessionLocal = sessionmaker(bind=engine, autoflush=True, autocommit=False)


def get_db():
    """FastAPI dependency: one database session per request."""
    with SessionLocal() as session:
        yield session
