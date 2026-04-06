"""
FastAPI Endpoints para Systematic Search
"""

from fastapi import APIRouter, Depends, HTTPException, Query, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from typing import List, Optional
import json
import logging

from backend.database.database import get_db
from backend.database.models import Search, Article, search_articles, ExportJob
from backend.schemas.search import (
    SearchRequest,
    SearchResponse,
    SearchDetailResponse,
    SearchWithArticlesResponse,
    ArticleSchema,
    ExportRequest,
    ExportJobResponse,
)
from backend.services.scraper_service import ScraperService, ExportService

router = APIRouter(
    prefix="/api/v1/search",
    tags=["search"],
    responses={404: {"description": "Not found"}},
)

logger = logging.getLogger(__name__)


@router.post("", response_model=SearchResponse, status_code=201)
def create_search(
    request: SearchRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Criar nova busca

    - **query**: Query de busca (obrigatório)
    - **sources**: Lista de fontes (padrão: ["arxiv", "google_scholar"])
    - **year_from**: Filtro de ano inicial
    - **year_to**: Filtro de ano final
    - **sort_by**: Ordenação (relevance ou date)
    - **pages**: Número de páginas

    Exemplo:
    ```json
    {
        "query": "machine learning",
        "sources": ["arxiv", "ieee"],
        "year_from": 2020,
        "year_to": 2026,
        "sort_by": "relevance",
        "pages": 2
    }
    ```
    """
    try:
        # Criar registro de busca
        search_record = Search(
            query=request.query,
            sources=json.dumps(request.sources),
            year_from=request.year_from,
            year_to=request.year_to,
            sort_by=request.sort_by,
            pages=request.pages,
            language=request.language,
            status="pending",
        )

        db.add(search_record)
        db.commit()
        db.refresh(search_record)

        # Executar busca em background
        background_tasks.add_task(
            _execute_search,
            search_id=search_record.id,
            request=request,
            db_url="sqlite:///./systematic_search.db",  # Passar URL para worker
        )

        logger.info(f"✅ Search created: {search_record.id}")

        return SearchResponse(
            id=search_record.id,
            query=request.query,
            sources=request.sources,
            status="pending",
            created_at=search_record.created_at.isoformat(),
            message="Search started successfully",
        )

    except Exception as e:
        logger.error(f"❌ Error creating search: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))


def _execute_search(search_id: str, request: SearchRequest, db_url: str):
    """Função executada em background para realizar a busca"""
    from backend.database.database import SessionLocal

    db = SessionLocal()
    start_time = datetime.utcnow()

    try:
        search_record = db.query(Search).filter(Search.id == search_id).first()
        if not search_record:
            logger.error(f"Search not found: {search_id}")
            return

        # Atualizar status
        search_record.status = "running"
        db.commit()

        # Opções por fonte
        source_options = {}
        if request.google_scholar_reviews_only:
            source_options["google_scholar"] = {"only_reviews": True}
        if request.ieee_content_type:
            source_options["ieee"] = {"content_type": request.ieee_content_type}
        if request.semantic_scholar_open_access_only:
            source_options["semantic_scholar"] = {"open_access_pdf": True}

        # Executar scraping
        scraper_service = ScraperService(
            sources=request.sources, source_options=source_options
        )

        articles_data, stats = scraper_service.search(
            query=request.query,
            year_from=request.year_from,
            year_to=request.year_to,
            sort_by=request.sort_by,
            pages=request.pages,
        )

        # Deduplicate
        articles_data = scraper_service.deduplicate(articles_data)

        # Sort
        articles_data = scraper_service.sort_articles(
            articles_data, sort_by=request.sort_by
        )

        # Salvar articles no banco
        for article_data in articles_data:
            # Verificar se já existe por DOI ou link
            existing = None
            if article_data.get("doi"):
                existing = (
                    db.query(Article).filter(Article.doi == article_data["doi"]).first()
                )
            elif article_data.get("link"):
                existing = (
                    db.query(Article)
                    .filter(Article.link == article_data["link"])
                    .first()
                )

            if not existing:
                # Criar novo artigo
                article = Article(
                    title=article_data.get("title", "N/A"),
                    authors=json.dumps(article_data.get("authors", [])),
                    date=article_data.get("date"),
                    description=article_data.get("description"),
                    link=article_data.get("link"),
                    doi=article_data.get("doi"),
                    citation=article_data.get("citation", 0),
                    source=article_data.get("source", "unknown"),
                    is_open_access=article_data.get("is_open_access", False),
                    pdf_available=article_data.get("pdf_available", False),
                    raw_data=json.dumps(article_data),
                )
                db.add(article)
                db.flush()
            else:
                article = existing

            # Associar com search (se não já associado)
            if article not in search_record.articles:
                search_record.articles.append(article)

        # Atualizar status e estatísticas
        execution_time = (datetime.utcnow() - start_time).total_seconds()
        search_record.status = "completed"
        search_record.total_results = len(articles_data)
        search_record.execution_time = execution_time

        db.commit()
        logger.info(
            f"✅ Search completed: {search_id} | {len(articles_data)} results | {execution_time:.2f}s"
        )

    except Exception as e:
        logger.error(f"❌ Error executing search {search_id}: {str(e)}")
        search_record = db.query(Search).filter(Search.id == search_id).first()
        if search_record:
            search_record.status = "failed"
            search_record.error = str(e)
            db.commit()

    finally:
        db.close()


@router.get("/{search_id}", response_model=SearchDetailResponse)
def get_search(search_id: str, db: Session = Depends(get_db)):
    """
    Obter detalhes de uma busca

    Retorna:
    - ID, query, fontes
    - Status (pending, running, completed, failed)
    - Estatísticas (total_results, execution_time)
    - Timestamps
    """
    search_record = db.query(Search).filter(Search.id == search_id).first()

    if not search_record:
        raise HTTPException(status_code=404, detail="Search not found")

    return SearchDetailResponse.from_orm(search_record)


@router.get("/{search_id}/articles", response_model=SearchWithArticlesResponse)
def get_search_articles(
    search_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    sort_by: str = Query("relevance", pattern="^(relevance|date|citations)$"),
    db: Session = Depends(get_db),
):
    """
    Obter artigos de uma busca com paginação

    - **skip**: Offset (padrão: 0)
    - **limit**: Número de resultados (padrão: 20, máx: 100)
    - **sort_by**: Ordenação (relevance, date, citations)
    """
    from sqlalchemy import and_
    
    search_record = db.query(Search).filter(Search.id == search_id).first()

    if not search_record:
        raise HTTPException(status_code=404, detail="Search not found")

    # Obter artigos vinculados a esta busca via tabela many-to-many
    articles_query = (
        db.query(Article)
        .join(search_articles)
        .filter(search_articles.c.search_id == search_id)
    )

    # Apply sorting
    if sort_by == "date":
        articles_query = articles_query.order_by(Article.date.desc())
    elif sort_by == "citations":
        articles_query = articles_query.order_by(Article.citation.desc())
    else:  # relevance
        articles_query = articles_query.order_by(Article.relevance_score.desc())

    total = articles_query.count()
    articles = articles_query.offset(skip).limit(limit).all()

    return SearchWithArticlesResponse(
        search=SearchDetailResponse.from_orm(search_record),
        articles=[ArticleSchema.from_orm(a) for a in articles],
        total=total,
    )


@router.get("", response_model=List[SearchDetailResponse])
def list_searches(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    status: Optional[str] = Query(None, pattern="^(pending|running|completed|failed)$"),
    db: Session = Depends(get_db),
):
    """
    Listar todas as buscas com paginação

    - **limit**: Número de resultados (padrão: 10, máx: 100)
    - **offset**: Offset (padrão: 0)
    - **status**: Filtrar por status (optional)
    """
    query = db.query(Search)

    if status:
        query = query.filter(Search.status == status)

    # Ordenar por mais reventes primeiro
    query = query.order_by(Search.created_at.desc())

    searches = query.offset(offset).limit(limit).all()

    return [SearchDetailResponse.from_orm(s) for s in searches]


@router.post("/{search_id}/export", response_model=ExportJobResponse, status_code=201)
def create_export_job(
    search_id: str,
    request: ExportRequest,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    """
    Criar job de export

    Formatos suportados:
    - csv
    - json
    - jsonl
    - bibtex
    """
    # Verificar se search existe
    search_record = db.query(Search).filter(Search.id == search_id).first()
    if not search_record:
        raise HTTPException(status_code=404, detail="Search not found")

    # Criar export job
    export_job = ExportJob(search_id=search_id, format=request.format, status="pending")

    db.add(export_job)
    db.commit()
    db.refresh(export_job)

    # Executar export em background
    background_tasks.add_task(
        _execute_export,
        export_job_id=export_job.id,
        search_id=search_id,
        format=request.format,
        db_url="sqlite:///./systematic_search.db",
    )

    return ExportJobResponse.from_orm(export_job)


def _execute_export(export_job_id: str, search_id: str, format: str, db_url: str):
    """Função executada em background para realizar export"""
    from backend.database.database import SessionLocal
    import os

    db = SessionLocal()

    try:
        export_job = db.query(ExportJob).filter(ExportJob.id == export_job_id).first()
        if not export_job:
            logger.error(f"Export job not found: {export_job_id}")
            return

        # Get articles
        search_record = db.query(Search).filter(Search.id == search_id).first()
        articles = [ArticleSchema.from_orm(a).dict() for a in search_record.articles]

        # Export
        export_service = ExportService()

        if format == "csv":
            content = export_service.to_csv(articles)
            filename = f"export_{search_id}.csv"
        elif format == "json":
            content = export_service.to_json(articles)
            filename = f"export_{search_id}.json"
        elif format == "jsonl":
            content = export_service.to_jsonl(articles)
            filename = f"export_{search_id}.jsonl"
        elif format == "bibtex":
            content = export_service.to_bibtex(articles)
            filename = f"export_{search_id}.bib"
        else:
            raise ValueError(f"Unknown format: {format}")

        # Salvar arquivo
        os.makedirs("exports", exist_ok=True)
        file_path = os.path.join("exports", filename)
        with open(file_path, "w", encoding="utf-8") as f:
            f.write(content)

        # Atualizar job
        export_job.status = "completed"
        export_job.file_path = file_path
        export_job.file_size = os.path.getsize(file_path)
        export_job.completed_at = datetime.utcnow()

        db.commit()
        logger.info(f"✅ Export completed: {export_job_id} | {file_path}")

    except Exception as e:
        logger.error(f"❌ Error exporting {export_job_id}: {str(e)}")
        export_job = db.query(ExportJob).filter(ExportJob.id == export_job_id).first()
        if export_job:
            export_job.status = "failed"
            db.commit()

    finally:
        db.close()


@router.get("/{search_id}/export/{export_job_id}", response_model=ExportJobResponse)
def get_export_job(search_id: str, export_job_id: str, db: Session = Depends(get_db)):
    """Obter status de um export job"""
    export_job = (
        db.query(ExportJob)
        .filter(ExportJob.id == export_job_id, ExportJob.search_id == search_id)
        .first()
    )

    if not export_job:
        raise HTTPException(status_code=404, detail="Export job not found")

    return ExportJobResponse.from_orm(export_job)


@router.delete("/{search_id}", status_code=204)
def delete_search(search_id: str, db: Session = Depends(get_db)):
    """Deletar uma busca e todos seus resultados"""
    search_record = db.query(Search).filter(Search.id == search_id).first()

    if not search_record:
        raise HTTPException(status_code=404, detail="Search not found")

    # Remover associações
    search_record.articles.clear()

    # Deletar
    db.delete(search_record)
    db.commit()

    logger.info(f"✅ Search deleted: {search_id}")
