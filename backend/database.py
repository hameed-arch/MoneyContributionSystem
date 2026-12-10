"""
Database configuration and session management using SQLAlchemy.
Supports PostgreSQL (local or Supabase) via DATABASE_URL environment variable,
and falls back to local SQLite (trust.db) for local development.
"""

import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

DB_PATH = BASE_DIR / "trust.db"

raw_db_url = os.getenv("DATABASE_URL", "").strip().strip('"').strip("'")
if raw_db_url:
    # SQLAlchemy 2.0 requires postgresql:// instead of postgres://
    if raw_db_url.startswith("postgres://"):
        raw_db_url = raw_db_url.replace("postgres://", "postgresql://", 1)
    SQLALCHEMY_DATABASE_URL = raw_db_url
else:
    SQLALCHEMY_DATABASE_URL = f"sqlite:///{DB_PATH.as_posix()}"

is_sqlite = SQLALCHEMY_DATABASE_URL.startswith("sqlite")

if is_sqlite:
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args={"check_same_thread": False}
    )
else:
    pg_connect_args = {}
    is_local_pg = (
        "localhost" in SQLALCHEMY_DATABASE_URL
        or "127.0.0.1" in SQLALCHEMY_DATABASE_URL
    )
    if "sslmode=" not in SQLALCHEMY_DATABASE_URL and not is_local_pg:
        pg_connect_args["sslmode"] = "require"
    engine = create_engine(
        SQLALCHEMY_DATABASE_URL,
        connect_args=pg_connect_args,
        pool_pre_ping=True,
        pool_recycle=300
    )

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """
    Dependency that provides a database session to FastAPI route handlers.
    Ensures the session is always closed after the request completes.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
