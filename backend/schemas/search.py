"""
Pydantic Schemas para validação e serialização
"""

from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class ArticleSchema(BaseModel):
    """Schema para representar um artigo"""

    id: str
    title: str
    authors: List[str] = []
    date: Optional[str] = None
    description: Optional[str] = None
    link: Optional[str] = None
    doi: Optional[str] = None
    citation: int = 0
    relevance_score: float = 0.0
    source: str
    is_open_access: bool = False
    pdf_available: bool = False
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class SearchRequest(BaseModel):
    """Schema para requisição de busca"""

    query: str = Field(..., min_length=1, max_length=500, description="Query de busca")
    sources: List[str] = Field(
        default=["arxiv", "google_scholar"], description="Fontes a buscar"
    )
    year_from: Optional[int] = Field(None, ge=1900, le=2100)
    year_to: Optional[int] = Field(None, ge=1900, le=2100)
    sort_by: str = Field(default="relevance", pattern="^(relevance|date)$")
    pages: int = Field(default=1, ge=1, le=10)
    language: Optional[str] = Field(default="en")

    # Source-specific options
    google_scholar_reviews_only: bool = False
    ieee_content_type: Optional[str] = None
    semantic_scholar_open_access_only: bool = False

    class Config:
        json_schema_extra = {
            "example": {
                "query": "machine learning",
                "sources": ["arxiv", "ieee"],
                "year_from": 2020,
                "year_to": 2026,
                "sort_by": "relevance",
                "pages": 1,
            }
        }


class SearchResponse(BaseModel):
    """Schema para resposta de criação de busca"""

    id: str
    query: str
    sources: List[str]
    status: str
    created_at: datetime
    message: str = "Search started successfully"

    class Config:
        json_schema_extra = {
            "example": {
                "id": "550e8400-e29b-41d4-a716-446655440000",
                "query": "machine learning",
                "sources": ["arxiv", "ieee"],
                "status": "pending",
                "created_at": "2026-04-05T12:00:00",
                "message": "Search started successfully",
            }
        }


class SearchDetailResponse(BaseModel):
    """Schema para detalhes completos da busca"""

    id: str
    query: str
    sources: str
    status: str
    total_results: int = 0
    execution_time: Optional[float] = None
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    sort_by: str = "relevance"
    language: str = "en"
    created_at: datetime
    updated_at: datetime
    error: Optional[str] = None
    results_count: int = 0

    class Config:
        from_attributes = True


class SearchWithArticlesResponse(BaseModel):
    """Schema para busca com artigos"""

    search: SearchDetailResponse
    articles: List[ArticleSchema] = []
    total: int = 0

    class Config:
        from_attributes = True


class ExportRequest(BaseModel):
    """Schema para solicitar export"""

    format: str = Field(..., pattern="^(csv|json|bibtex|jsonl)$")

    class Config:
        json_schema_extra = {"example": {"format": "csv"}}


class ExportJobResponse(BaseModel):
    """Schema para resposta de export job"""

    id: str
    search_id: str
    format: str
    status: str
    file_path: Optional[str] = None
    file_size: Optional[int] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class HealthResponse(BaseModel):
    """Schema para health check"""

    status: str = "healthy"
    version: str
    database: str
    environment: str


class ErrorResponse(BaseModel):
    """Schema para respostas de erro"""

    detail: str
    error_code: Optional[str] = None
    timestamp: str
