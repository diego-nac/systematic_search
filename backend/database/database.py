"""
Configuração do banco de dados SQLite
"""

import os
from typing import Generator
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.pool import StaticPool

from .models import Base

# Configuração do banco
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./systematic_search.db")

# Engine com pooling desabilitado para SQLite (melhor para local)
engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {},
    poolclass=StaticPool if "sqlite" in DATABASE_URL else None,
    echo=os.getenv("SQL_ECHO", "false").lower() == "true",  # Log queries
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def get_db() -> Generator[Session, None, None]:
    """
    Dependency injection para obter session do banco

    Uso em FastAPI:
    @app.get("/items")
    def read_items(db: Session = Depends(get_db)):
        ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Criar todas as tabelas"""
    Base.metadata.create_all(bind=engine)
    print("✅ Banco de dados inicializado!")


def drop_all_tables():
    """Deletar todas as tabelas (CUIDADO!)"""
    Base.metadata.drop_all(bind=engine)
    print("⚠️ Todas as tabelas foram deletadas!")
