"""Подключение к базе данных (SQLAlchemy 2.0, PostgreSQL/psycopg)."""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionFactory = sessionmaker(bind=engine, expire_on_commit=False)


def get_session():
    session = SessionFactory()
    try:
        yield session
    finally:
        session.close()
