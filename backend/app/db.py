from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from .config import settings

engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if settings.database_url.startswith("sqlite") else {})

if settings.database_url.startswith("postgresql"):
    from sqlalchemy import text as _text
    with engine.connect() as _c:
        _c.execute(_text("CREATE EXTENSION IF NOT EXISTS vector"))
        _c.commit()
SessionLocal = sessionmaker(bind=engine, autoflush=False)

class Base(DeclarativeBase):
    pass

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
