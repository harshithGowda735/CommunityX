import os

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker


engine = create_engine(
    os.environ.get(
        "DATABASE_URL",
        "postgresql+psycopg://sakhie:sakhie@127.0.0.1:5432/sakhie",
    ),
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
