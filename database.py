import os
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

# Используем PostgreSQL на Render, SQLite локально
if os.environ.get("RENDER") or os.environ.get("DATABASE_URL"):
    # На Render или с переменной DATABASE_URL - PostgreSQL
    DATABASE_URL = os.environ.get("DATABASE_URL", "")
    if DATABASE_URL and DATABASE_URL.startswith("postgres://"):
        DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)
else:
    # Локально - SQLite
    DATABASE_URL = "sqlite:///./recipes.db"

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    pool_pre_ping=True  # Для лучшей работы с PostgreSQL
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

print(f"📊 Используется база данных: {DATABASE_URL[:50]}...")
