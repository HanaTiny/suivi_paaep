from sqlalchemy import MetaData, create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

from .config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True, future=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)

Base = declarative_base(metadata=MetaData(schema=settings.db_schema))


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
