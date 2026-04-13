from __future__ import annotations

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker


class Base(DeclarativeBase):
    pass


class Database:
    def __init__(self) -> None:
        self.engine = None
        self.SessionLocal = None
        self._database_url = ""

    def configure(self, database_url: str) -> None:
        if self._database_url == database_url and self.engine is not None and self.SessionLocal is not None:
            return
        connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        self.engine = create_engine(database_url, connect_args=connect_args, future=True)
        self.SessionLocal = sessionmaker(bind=self.engine, autoflush=False, autocommit=False, expire_on_commit=False)
        self._database_url = database_url

    def session(self):
        if self.SessionLocal is None:
            raise RuntimeError("Database is not configured")
        return self.SessionLocal()


db = Database()


def init_database(database_url: str) -> None:
    db.configure(database_url)
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=db.engine)