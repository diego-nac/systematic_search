"""
SQLAlchemy ORM Models para Systematic Search
"""

from sqlalchemy import (
    Column,
    Integer,
    String,
    DateTime,
    Float,
    Text,
    ForeignKey,
    Table,
    Boolean,
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()

# Association table para relacionamento many-to-many
search_articles = Table(
    "search_articles",
    Base.metadata,
    Column("search_id", String, ForeignKey("searches.id"), primary_key=True),
    Column("article_id", String, ForeignKey("articles.id"), primary_key=True),
)


class Search(Base):
    """Modelo para representar uma busca realizada"""

    __tablename__ = "searches"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    query = Column(String, nullable=False, index=True)
    sources = Column(String, nullable=False)  # JSON string: ["arxiv", "ieee"]

    # Filters
    year_from = Column(Integer, nullable=True)
    year_to = Column(Integer, nullable=True)
    sort_by = Column(String, default="relevance")
    pages = Column(Integer, default=1)
    language = Column(String, default="en", nullable=True)

    # Status
    status = Column(String, default="pending")  # pending, running, completed, failed
    error = Column(Text, nullable=True)

    # Statistics
    total_results = Column(Integer, default=0)
    execution_time = Column(Float, nullable=True)  # segundos

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relations
    articles = relationship("Article", secondary=search_articles, backref="searches")

    def to_dict(self):
        return {
            "id": self.id,
            "query": self.query,
            "sources": self.sources,
            "status": self.status,
            "total_results": self.total_results,
            "year_from": self.year_from,
            "year_to": self.year_to,
            "sort_by": self.sort_by,
            "language": self.language,
            "execution_time": self.execution_time,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "error": self.error,
            "results_count": len(self.articles),
        }


class Article(Base):
    """Modelo para representar um artigo acadêmico"""

    __tablename__ = "articles"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))

    # Metadata básica
    title = Column(String, nullable=False, index=True)
    authors = Column(String, nullable=True)  # JSON string: ["Author A", "Author B"]
    date = Column(String, nullable=True)  # YYYY ou YYYY-MM-DD
    description = Column(Text, nullable=True)

    # Links
    link = Column(String, nullable=True, unique=True)
    doi = Column(String, nullable=True, unique=True, index=True)

    # Metadata de citação/relevância
    citation = Column(Integer, default=0)  # número de citações
    relevance_score = Column(Float, default=0.0)  # 0-1, score de relevância

    # Fonte
    source = Column(String, nullable=False, index=True)  # arxiv, ieee, springer, etc

    # Cache de HTML (opcional, para acelerar re-parsing)
    cached_html = Column(Text, nullable=True)

    # Status
    is_open_access = Column(Boolean, default=False)
    pdf_available = Column(Boolean, default=False)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    raw_data = Column(Text, nullable=True)  # JSON string com todos os dados originais

    def to_dict(self):
        import json

        authors = []
        if self.authors:
            try:
                authors = json.loads(self.authors)
            except:
                authors = [self.authors]

        return {
            "id": self.id,
            "title": self.title,
            "authors": authors,
            "date": self.date,
            "description": self.description,
            "link": self.link,
            "doi": self.doi,
            "citation": self.citation,
            "relevance_score": self.relevance_score,
            "source": self.source,
            "is_open_access": self.is_open_access,
            "pdf_available": self.pdf_available,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class ExportJob(Base):
    """Modelo para rastrear jobs de export"""

    __tablename__ = "export_jobs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    search_id = Column(String, ForeignKey("searches.id"), nullable=False)

    format = Column(String, nullable=False)  # csv, json, bibtex, jsonl
    status = Column(String, default="pending")  # pending, processing, completed, failed

    file_path = Column(String, nullable=True)
    file_size = Column(Integer, nullable=True)  # bytes

    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "search_id": self.search_id,
            "format": self.format,
            "status": self.status,
            "file_path": self.file_path,
            "file_size": self.file_size,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "completed_at": self.completed_at.isoformat()
            if self.completed_at
            else None,
        }
