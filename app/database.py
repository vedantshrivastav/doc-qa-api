import os

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

DATABASE_URL = os.getenv("DATABASE_URL") or "sqlite:///./docqa.db"

# SQLite normally refuses to let one connection be used by several threads.
# FastAPI may use different threads within one request, so we turn that check off.
connect_args = {}
if DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(DATABASE_URL, connect_args=connect_args)

SessionLocal = sessionmaker(bind=engine)


class Base(DeclarativeBase):
    """Parent class of every database model."""


def get_db():
    """Give one database session to a request, and always close it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
