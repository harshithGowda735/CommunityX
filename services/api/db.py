import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


def normalize_database_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


engine = create_engine(
    normalize_database_url(
        os.environ.get(
            "DATABASE_URL",
            "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5432/sakhie",
        )
    ),
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
