# 🎨 Arquitetura UI/API - Systematic Search

## 🎯 Visão Geral

```
┌─────────────────────────────────────────────────────────────┐
│                    User Interface (React)                    │
│  ┌──────────────┐ ┌──────────────┐ ┌──────────────┐        │
│  │ SearchBuilder│ │ SourceToggle │ │  FilterPanel │        │
│  └──────┬───────┘ └──────┬───────┘ └──────┬───────┘        │
│         └──────────────┬──────────────────┘                 │
│                        ▼                                     │
│         ┌─────────────────────────────┐                     │
│         │   Results Grid / Cards      │                     │
│         │  (infinite scroll, sort)    │                     │
│         └─────────────────────────────┘                     │
│                        ▲                                     │
└────────────────────────┼─────────────────────────────────────┘
                         │ WebSocket (realtime logs)
                         │ HTTP REST API
                         ▼
┌──────────────────────────────────────────────────────────────┐
│                FastAPI Backend (Python)                      │
│                                                               │
│  ┌──────────────────────────────────────────────────────┐   │
│  │  REST Endpoints                                      │   │
│  │  POST /search         POST /deduplicate             │   │
│  │  GET /search/{id}     POST /export                  │   │
│  │  GET /sources         WebSocket /ws/logs/{id}      │   │
│  └──────────────────────────────────────────────────────┘   │
│                         │                                    │
│  ┌──────────────────────▼──────────────────────────────┐   │
│  │  Task Queue (Celery + Redis)                        │   │
│  │  ├─ async_search(query, sources, filters)          │   │
│  │  ├─ export_results(search_id, format)              │   │
│  │  └─ deduplicate_articles(articles)                 │   │
│  └──────────────────────────────────────────────────────┘   │
│                         │                                    │
│  ┌──────────────────────▼──────────────────────────────┐   │
│  │  Scraper Orchestrator (CLI refatorado)             │   │
│  │  ├─ Reutiliza scrapers existentes                   │   │
│  │  ├─ Gerencia rate limiting & timeouts              │   │
│  │  └─ Emite eventos para WebSocket                    │   │
│  └──────────────────────────────────────────────────────┘   │
│                         │                                    │
└─────────────────────────┼──────────────────────────────────┘
                          ▼
┌──────────────────────────────────────────────────────────────┐
│           Database Layer (PostgreSQL / SQLite)               │
│                                                               │
│  ┌─────────────────┐  ┌──────────────┐  ┌─────────────┐    │
│  │   searches      │  │   articles   │  │ export_jobs │    │
│  ├─ id (PK)       │  ├─ id (PK)    │  ├─ id (PK)   │    │
│  ├─ query         │  ├─ title      │  ├─ search_id │    │
│  ├─ sources (JSON)│  ├─ link       │  ├─ format    │    │
│  ├─ filters (JSON)│  ├─ doi        │  ├─ status    │    │
│  ├─ status       │  ├─ source     │  └─ created_at│    │
│  └─ created_at   │  └─ created_at │                     │
│                                                               │
│  ┌────────────────────────────────────┐                    │
│  │ search_articles (M2M)              │                    │
│  ├─ search_id (FK) + article_id (FK) │                    │
│  └────────────────────────────────────┘                    │
└──────────────────────────────────────────────────────────────┘
```

---

## 📁 Estrutura de Diretórios Proposta

```
systematic-search/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app factory
│   │   ├── config.py               # Configurações (Pydantic)
│   │   │
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── search.py       # POST /search, GET /search/{id}
│   │   │   │   ├── sources.py      # GET /sources
│   │   │   │   ├── export.py       # POST /export
│   │   │   │   ├── articles.py     # GET /articles, POST /deduplicate
│   │   │   │   └── websocket.py    # WebSocket /ws/logs/{id}
│   │   │   └── router.py           # Agregador de endpoints
│   │   │
│   │   ├── schemas/
│   │   │   ├── search.py           # SearchRequest, SearchResponse
│   │   │   ├── article.py          # ArticleSchema (extends models.Article)
│   │   │   ├── export.py           # ExportRequest, ExportResponse
│   │   │   └── websocket.py        # LogMessage, ProgressUpdate
│   │   │
│   │   ├── models/                 # SQLAlchemy ORM (+ existentes)
│   │   │   ├── search.py           # Search, SearchArticle
│   │   │   ├── article.py          # Article (DB model)
│   │   │   └── export_job.py       # ExportJob
│   │   │
│   │   ├── tasks/
│   │   │   ├── __init__.py
│   │   │   ├── celery_app.py       # Celery setup
│   │   │   ├── search_tasks.py     # @task async_search
│   │   │   ├── export_tasks.py     # @task export_to_format
│   │   │   └── cleanup_tasks.py    # @task periodic cleanup
│   │   │
│   │   ├── services/
│   │   │   ├── search_service.py   # Orquestrador de searches
│   │   │   ├── scraper_service.py  # Wrapper dos scrapers existentes
│   │   │   ├── export_service.py   # Múltiplos formatos (JSONL, CSV, BibTeX)
│   │   │   └── dedup_service.py    # Deduplicação por DOI/titulo
│   │   │
│   │   ├── db/
│   │   │   ├── __init__.py
│   │   │   ├── session.py          # SQLAlchemy session factory
│   │   │   └── migrations/         # Alembic migrations
│   │   │       ├── versions/
│   │   │       └── env.py
│   │   │
│   │   ├── utils/
│   │   │   ├── logger.py           # Logging com event emitter
│   │   │   ├── exceptions.py       # Custom exceptions
│   │   │   └── validators.py       # Pydantic validators
│   │   │
│   │   └── dependencies.py         # FastAPI dependencies (DB, auth, etc)
│   │
│   ├── tests/
│   │   ├── test_search.py
│   │   ├── test_export.py
│   │   └── conftest.py
│   │
│   ├── requirements.txt           # Backend dependencies
│   ├── docker/Dockerfile          # Container backend
│   └── .env.example
│
├── frontend/
│   ├── public/
│   ├── src/
│   │   ├── index.tsx              # React entry
│   │   ├── App.tsx                # Root component
│   │   │
│   │   ├── components/
│   │   │   ├── SearchBuilder.tsx   # Query + source selector + filters
│   │   │   ├── SourceToggle.tsx    # Multi-select de sources
│   │   │   ├── FilterPanel.tsx     # Filters avançados (por source)
│   │   │   ├── ResultsGrid.tsx     # Cards + infinite scroll
│   │   │   ├── ResultCard.tsx      # Card individual (article)
│   │   │   ├── ExportModal.tsx     # Modal para exportar
│   │   │   ├── ProgressBar.tsx     # WebSocket realtime progress
│   │   │   └── LogViewer.tsx       # Realtime logs
│   │   │
│   │   ├── pages/
│   │   │   ├── SearchPage.tsx      # Layout principal
│   │   │   ├── HistoryPage.tsx     # Buscas anteriores
│   │   │   └── SettingsPage.tsx    # Configurações
│   │   │
│   │   ├── hooks/
│   │   │   ├── useSearch.ts        # Custom hook: search logic
│   │   │   ├── useWebSocket.ts     # Custom hook: realtime logs
│   │   │   └── useExport.ts        # Custom hook: export logic
│   │   │
│   │   ├── api/
│   │   │   ├── client.ts           # Axios instance
│   │   │   └── endpoints.ts        # API endpoints (constants)
│   │   │
│   │   ├── types/
│   │   │   └── index.ts            # TypeScript interfaces
│   │   │
│   │   ├── styles/
│   │   │   └── globals.css         # Tailwind + custom styles
│   │   │
│   │   └── utils/
│   │       └── formatters.ts       # Date, citation count, etc
│   │
│   ├── package.json
│   ├── vite.config.ts
│   └── tailwind.config.js
│
├── docker-compose.yml              # Orquestra: backend, frontend, db, redis
├── pyproject.toml                  # (existente, atualizar)
└── docs/
    └── ARCHITECTURE_UI_API.md      # (este arquivo)
```

---

## 🔧 Backend: FastAPI Setup

### 1. **Instalação de Dependências**

```bash
# Add to pyproject.toml [dependencies]
fastapi = "^0.104.0"
uvicorn = "^0.24.0"
sqlalchemy = "^2.0.0"
alembic = "^1.12.0"
pydantic-settings = "^2.0.0"
celery = "^5.3.0"
redis = "^5.0.0"
psycopg2-binary = "^2.9.9"  # PostgreSQL driver
python-multipart = "^0.0.6"
cors = "via FastAPI middleware"
```

### 2. **app/main.py** - Factory da aplicação

```python
from fastapi import FastAPI
from fastapi.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.api.router import api_router
from app.db.session import init_db
from app.config import settings

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await init_db()
    yield
    # Shutdown
    print("Shutdown...")

def create_app() -> FastAPI:
    app = FastAPI(
        title="Systematic Search API",
        description="Multi-source academic paper scraper",
        version="0.1.1",
        lifespan=lifespan
    )
    
    # CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,  # ["http://localhost:3000"]
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Routers
    app.include_router(api_router, prefix="/api/v1")
    
    # Health check
    @app.get("/health")
    async def health():
        return {"status": "ok"}
    
    return app

app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )
```

### 3. **app/schemas/search.py** - Pydantic schemas

```python
from pydantic import BaseModel, Field
from typing import Optional, List, Dict
from datetime import datetime

class SourceOption(BaseModel):
    """Opções específicas por fonte (ex: ieee max_workers, gs language)"""
    name: str  # "ieee" | "google_scholar" | etc
    options: Dict[str, any] = {}  # { "max_workers": 5, "content_type": "Journals" }

class SearchFilters(BaseModel):
    """Filtros genéricos"""
    year_from: Optional[int] = None
    year_to: Optional[int] = None
    sort_by: Optional[str] = "relevance"  # relevance | date
    results_per_page: Optional[int] = 10

class SearchRequest(BaseModel):
    """Request Body: POST /search"""
    query: str = Field(..., min_length=1, description="Search query")
    sources: List[str] = Field(default=["arxiv"], description="Scraper sources")
    pages: int = Field(default=1, ge=1, le=10)  # max 10 pages
    filters: SearchFilters = Field(default_factory=SearchFilters)
    source_options: List[SourceOption] = Field(default=[])  # Por-source config
    run_deduplication: bool = False  # Remover duplicatas após scrape?

class ArticleSchema(BaseModel):
    """Response: artigos individuais"""
    id: int
    title: str
    link: str
    description: Optional[str]
    date: Optional[str]
    citation: Optional[int]
    authors: Optional[List[str]]
    doi: Optional[str]
    source: str
    retrieved_at: datetime
    
    class Config:
        from_attributes = True

class SearchResponse(BaseModel):
    """Response: GET /search/{id}"""
    id: str  # UUID
    query: str
    sources: List[str]
    status: str  # "pending" | "running" | "completed" | "failed"
    total_results: int
    results: List[ArticleSchema]  # Primeiros 20, depois paginado
    progress: Dict[str, int]  # { "arxiv": 10, "ieee": 5 } (artigos por fonte)
    started_at: datetime
    completed_at: Optional[datetime]
    error_message: Optional[str]

class ExportRequest(BaseModel):
    search_id: str
    format: str  # "jsonl" | "csv" | "bibtex" | "json"
    fields: Optional[List[str]] = None  # Quais campos exportar

class ExportResponse(BaseModel):
    job_id: str
    status: str  # "queued" | "processing" | "completed"
    format: str
    download_url: Optional[str]  # Gerado quando completed
    created_at: datetime
```

### 4. **app/api/v1/search.py** - Endpoints de busca

```python
from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from uuid import uuid4
from datetime import datetime

from app.schemas.search import SearchRequest, SearchResponse, ArticleSchema
from app.tasks.celery_app import async_search
from app.services.search_service import SearchService
from app.db.session import get_db

router = APIRouter(prefix="/search", tags=["Search"])

@router.post("", response_model=SearchResponse)
async def create_search(
    request: SearchRequest,
    db: Session = Depends(get_db)
):
    """
    Inicia nova busca assíncrona
    
    Retorna job_id para polling ou WebSocket
    """
    search_id = str(uuid4())
    
    # Salvar search no DB
    search_db = SearchService.create_search(
        db=db,
        search_id=search_id,
        query=request.query,
        sources=request.sources,
        filters=request.filters.dict(),
        source_options=[opt.dict() for opt in request.source_options]
    )
    
    # Disparar task assíncrona no Celery
    task = async_search.delay(
        search_id=search_id,
        query=request.query,
        sources=request.sources,
        filters=request.filters.dict(),
        source_options=[opt.dict() for opt in request.source_options],
        run_deduplication=request.run_deduplication
    )
    
    # Salvar task_id para rastrear
    search_db.celery_task_id = task.id
    db.commit()
    
    return SearchResponse(
        id=search_id,
        query=request.query,
        sources=request.sources,
        status="pending",
        total_results=0,
        results=[],
        progress={src: 0 for src in request.sources},
        started_at=datetime.now(),
        completed_at=None
    )

@router.get("/{search_id}", response_model=SearchResponse)
async def get_search(search_id: str, db: Session = Depends(get_db)):
    """
    Recupera status e resultados de uma busca
    
    Suporta polling para frontend
    """
    search = SearchService.get_search(db, search_id)
    
    if not search:
        raise HTTPException(status_code=404, detail="Search not found")
    
    articles = [ArticleSchema.from_orm(a) for a in search.articles]
    
    return SearchResponse(
        id=search.id,
        query=search.query,
        sources=search.sources,
        status=search.status,
        total_results=len(articles),
        results=articles[:20],  # Primeiros 20 para initial load
        progress=search.progress_metrics,  # Calcula do DB
        started_at=search.created_at,
        completed_at=search.completed_at,
        error_message=search.error_message
    )

@router.get("/{search_id}/articles")
async def list_articles(
    search_id: str,
    skip: int = 0,
    limit: int = 20,
    db: Session = Depends(get_db)
):
    """
    Paginação de artigos (para infinite scroll no frontend)
    """
    articles = SearchService.get_articles(db, search_id, skip, limit)
    return [ArticleSchema.from_orm(a) for a in articles]
```

### 5. **app/api/v1/websocket.py** - Realtime logs

```python
from fastapi import APIRouter, WebSocket, Depends
from app.services.search_service import SearchService
import json

router = APIRouter(prefix="/ws", tags=["WebSocket"])

@router.websocket("/logs/{search_id}")
async def websocket_logs(websocket: WebSocket, search_id: str):
    """
    WebSocket: Stream realtime de logs e progresso
    
    Mensagens emitidas:
    - { "type": "progress", "source": "arxiv", "count": 10 }
    - { "type": "log", "level": "INFO", "message": "Scraping page 1..." }
    - { "type": "complete", "total": 150, "status": "completed" }
    """
    await websocket.accept()
    
    try:
        # Registrar subscriber
        SearchService.subscribe_to_updates(search_id, websocket)
        
        # Keep connection alive
        while True:
            data = await websocket.receive_text()
            if data == "ping":
                await websocket.send_json({"type": "pong"})
    
    except Exception as e:
        await websocket.close(code=1000)
    
    finally:
        SearchService.unsubscribe_from_updates(search_id, websocket)
```

### 6. **app/tasks/search_tasks.py** - Celery tasks

```python
from celery import shared_task
from app.services.scraper_service import ScraperService
from app.db.session import SessionLocal
from typing import List, Dict
import json

@shared_task(bind=True)
def async_search(
    self,
    search_id: str,
    query: str,
    sources: List[str],
    filters: Dict,
    source_options: List[Dict],
    run_deduplication: bool = False
):
    """
    Task Celery: Executa scraping assíncrono
    
    Emite eventos para WebSocket em tempo real
    """
    db = SessionLocal()
    
    try:
        # Iniciar busca
        scraper_service = ScraperService(
            search_id=search_id,
            db=db,
            on_update=lambda msg: emit_update(search_id, msg)
        )
        
        # Executar scrapers
        all_articles = []
        for source in sources:
            # Obter opciones específicas dessa fonte
            src_options = next(
                (opt["options"] for opt in source_options if opt["name"] == source),
                {}
            )
            
            articles = scraper_service.scrape(
                source=source,
                query=query,
                filters=filters,
                **src_options
            )
            
            all_articles.extend(articles)
            
            # Emitir progresso
            emit_update(search_id, {
                "type": "progress",
                "source": source,
                "count": len(articles)
            })
        
        # Deduplicar se solicitado
        if run_deduplication:
            from app.services.dedup_service import DedupService
            all_articles = DedupService.deduplicate(all_articles)
        
        # Salvar no DB
        from app.services.search_service import SearchService
        SearchService.save_articles(db, search_id, all_articles)
        
        # Marcar como completo
        emit_update(search_id, {
            "type": "complete",
            "total": len(all_articles),
            "status": "completed"
        })
        
        return {"search_id": search_id, "total": len(all_articles)}
    
    except Exception as e:
        emit_update(search_id, {
            "type": "error",
            "message": str(e),
            "status": "failed"
        })
        raise
    
    finally:
        db.close()

def emit_update(search_id: str, message: Dict):
    """Helper: Emitir evento para subscribers do WebSocket"""
    # Usar Redis Pub/Sub para comunicar entre Celery e FastAPI
    from redis import Redis
    r = Redis()
    r.publish(f"search:{search_id}:updates", json.dumps(message))
```

---

## 🎨 Frontend: React + TypeScript

### 1. **Estrutura de Componentes**

```tsx
// src/components/SearchBuilder.tsx
import { useState } from 'react'
import SourceToggle from './SourceToggle'
import FilterPanel from './FilterPanel'

export default function SearchBuilder({ onSearch }: IProps) {
  const [query, setQuery] = useState('')
  const [selectedSources, setSelectedSources] = useState<string[]>(['arxiv'])
  const [filters, setFilters] = useState({
    yearFrom: null,
    yearTo: null,
    sortBy: 'relevance',
    resultsPerPage: 10
  })
  const [sourceOptions, setSourceOptions] = useState({})
  
  const handleSearch = async () => {
    const request = {
      query,
      sources: selectedSources,
      pages: 1,
      filters,
      source_options: Object.entries(sourceOptions).map(([name, options]) => ({
        name,
        options
      }))
    }
    
    onSearch(request)
  }
  
  return (
    <div className="p-6 bg-white rounded-lg shadow-md">
      {/* Query Input */}
      <input
        type="text"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        placeholder="What papers are you looking for?"
        className="w-full px-4 py-2 border rounded-lg font-medium text-lg"
      />
      
      {/* Source Selector */}
      <SourceToggle
        selected={selectedSources}
        onChange={setSelectedSources}
        onOptionsChange={setSourceOptions}
      />
      
      {/* Filters */}
      <FilterPanel
        filters={filters}
        onChange={setFilters}
        selectedSources={selectedSources}
      />
      
      {/* Search Button */}
      <button
        onClick={handleSearch}
        disabled={!query}
        className="mt-4 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50"
      >
        🔍 Search Across {selectedSources.length} Source{selectedSources.length > 1 ? 's' : ''}
      </button>
    </div>
  )
}
```

```tsx
// src/components/SourceToggle.tsx
import { API_SOURCES } from '@/api/endpoints'
import { useState } from 'react'

export default function SourceToggle({ selected, onChange, onOptionsChange }: IProps) {
  const [showOptions, setShowOptions] = useState<string | null>(null)
  
  const sources = [
    { id: 'arxiv', label: 'arXiv', icon: '📚', color: 'bg-red-100' },
    { id: 'ieee', label: 'IEEE', icon: '⚙️', color: 'bg-blue-100' },
    { id: 'springer', label: 'Springer', icon: '📖', color: 'bg-yellow-100' },
    { id: 'sciencedirect', label: 'ScienceDirect', icon: '🔬', color: 'bg-green-100' },
    { id: 'google_scholar', label: 'Google Scholar', icon: '🎓', color: 'bg-purple-100' },
    { id: 'semantic_scholar', label: 'Semantic Scholar', icon: '🧠', color: 'bg-indigo-100' }
  ]
  
  return (
    <div className="mt-6">
      <h3 className="text-sm font-semibold mb-3">Select Data Sources</h3>
      
      <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
        {sources.map(source => (
          <div key={source.id} className="relative">
            <button
              onClick={() => {
                onChange(
                  selected.includes(source.id)
                    ? selected.filter(s => s !== source.id)
                    : [...selected, source.id]
                )
              }}
              className={`w-full p-3 rounded-lg border-2 transition ${
                selected.includes(source.id)
                  ? 'border-blue-500 bg-blue-50'
                  : 'border-gray-200 bg-gray-50'
              }`}
            >
              <div className="text-2xl">{source.icon}</div>
              <div className="text-sm font-medium mt-1">{source.label}</div>
              <input
                type="checkbox"
                checked={selected.includes(source.id)}
                onChange={() => {}}
                className="absolute top-2 right-2"
              />
            </button>
            
            {/* Source-specific options button */}
            {selected.includes(source.id) && (
              <button
                onClick={() => setShowOptions(showOptions === source.id ? null : source.id)}
                className="mt-1 text-xs text-blue-600 hover:underline"
              >
                ⚙️ Options
              </button>
            )}
            
            {/* Modal de options (simplificado) */}
            {showOptions === source.id && (
              <SourceOptionsModal
                source={source.id}
                onSave={(opts) => {
                  onOptionsChange(prev => ({ ...prev, [source.id]: opts }))
                  setShowOptions(null)
                }}
              />
            )}
          </div>
        ))}
      </div>
    </div>
  )
}
```

```tsx
// src/components/ResultsGrid.tsx
import { useEffect, useRef, useCallback } from 'react'
import ResultCard from './ResultCard'
import { useInfiniteQuery } from '@tanstack/react-query'

export default function ResultsGrid({ searchId }: { searchId: string }) {
  const {
    data,
    fetchNextPage,
    hasNextPage,
    isFetching
  } = useInfiniteQuery({
    queryKey: ['articles', searchId],
    queryFn: ({ pageParam = 0 }) =>
      fetch(`/api/v1/search/${searchId}/articles?skip=${pageParam}&limit=20`)
        .then(r => r.json()),
    getNextPageParam: (lastPage, pages) =>
      lastPage.length === 20 ? pages.length * 20 : undefined
  })
  
  const observerTarget = useRef<HTMLDivElement>(null)
  
  // Infinite scroll
  useEffect(() => {
    const observer = new IntersectionObserver(
      ([{ isIntersecting }]) => {
        if (isIntersecting && hasNextPage && !isFetching) {
          fetchNextPage()
        }
      }
    )
    
    if (observerTarget.current) {
      observer.observe(observerTarget.current)
    }
    
    return () => observer.disconnect()
  }, [fetchNextPage, hasNextPage, isFetching])
  
  const articles = data?.pages.flat() || []
  
  return (
    <>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 mt-8">
        {articles.map((article) => (
          <ResultCard key={article.id} article={article} />
        ))}
      </div>
      
      {/* Loading indicator */}
      {isFetching && (
        <div className="mt-8 text-center">
          <div className="inline-block animate-spin">⏳</div> Loading more...
        </div>
      )}
      
      {/* Infinite scroll target */}
      <div ref={observerTarget} className="mt-8 h-10" />
    </>
  )
}
```

```tsx
// src/components/ResultCard.tsx
import type { IArticle } from '@/types'

export default function ResultCard({ article }: { article: IArticle }) {
  const getDOILink = (doi: string | null) =>
    doi ? `https://doi.org/${doi}` : null
  
  const sources_icons: Record<string, string> = {
    arxiv: '📚',
    ieee: '⚙️',
    springer: '📖',
    sciencedirect: '🔬',
    google_scholar: '🎓',
    semantic_scholar: '🧠'
  }
  
  return (
    <div className="bg-white rounded-lg shadow-md p-4 hover:shadow-lg transition">
      {/* Header */}
      <div className="flex justify-between items-start mb-3">
        <span className="text-2xl">{sources_icons[article.source]}</span>
        {article.citation && (
          <span className="bg-orange-100 text-orange-800 px-3 py-1 rounded-full text-sm font-medium">
            📊 {article.citation.toLocaleString()} cites
          </span>
        )}
      </div>
      
      {/* Title */}
      <h3 className="text-lg font-bold mb-2 line-clamp-2">
        <a
          href={article.link}
          target="_blank"
          rel="noopener noreferrer"
          className="text-blue-600 hover:underline"
        >
          {article.title}
        </a>
      </h3>
      
      {/* Authors */}
      {article.authors && (
        <p className="text-sm text-gray-600 mb-2 line-clamp-1">
          ✍️ {article.authors.join(', ')}
        </p>
      )}
      
      {/* Description */}
      {article.description && (
        <p className="text-sm text-gray-700 mb-3 line-clamp-3">
          {article.description}
        </p>
      )}
      
      {/* Metadata */}
      <div className="flex justify-between items-center text-xs text-gray-500 mb-3">
        <span>{article.date || 'N/A'}</span>
        <span className="bg-gray-100 px-2 py-1 rounded">{article.source}</span>
      </div>
      
      {/* DOI */}
      {article.doi && (
        <div className="mb-3">
          <code className="text-xs bg-gray-100 px-2 py-1 rounded">DOI: {article.doi}</code>
        </div>
      )}
      
      {/* Actions */}
      <div className="flex gap-2">
        <a
          href={article.link}
          target="_blank"
          rel="noopener noreferrer"
          className="flex-1 px-3 py-2 bg-blue-600 text-white rounded text-sm font-medium hover:bg-blue-700"
        >
          🔗 Open
        </a>
        
        {getDOILink(article.doi) && (
          <a
            href={getDOILink(article.doi)!}
            target="_blank"
            rel="noopener noreferrer"
            className="flex-1 px-3 py-2 bg-gray-600 text-white rounded text-sm font-medium hover:bg-gray-700"
          >
            📄 DOI
          </a>
        )}
      </div>
    </div>
  )
}
```

### 2. **Custom Hooks**

```tsx
// src/hooks/useSearch.ts
import { useState, useCallback } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import type { SearchRequest, SearchResponse } from '@/types'

export function useSearch() {
  const [searchId, setSearchId] = useState<string | null>(null)
  
  // POST /search
  const createSearch = useMutation({
    mutationFn: (request: SearchRequest) =>
      fetch('/api/v1/search', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(request)
      }).then(r => r.json() as Promise<SearchResponse>),
    onSuccess: (data) => setSearchId(data.id)
  })
  
  // GET /search/{id}
  const search = useQuery({
    queryKey: ['search', searchId],
    queryFn: () =>
      fetch(`/api/v1/search/${searchId}`)
        .then(r => r.json() as Promise<SearchResponse>),
    enabled: !!searchId,
    refetchInterval: 2000 // Poll a cada 2s
  })
  
  return {
    searchId,
    search: search.data,
    isLoading: search.isLoading || createSearch.isPending,
    error: search.error || createSearch.error,
    createSearch: createSearch.mutate,
    isSearching: search.data?.status === 'running'
  }
}
```

```tsx
// src/hooks/useWebSocket.ts
import { useEffect, useRef, useState } from 'react'

export function useWebSocket(searchId: string | null) {
  const socketRef = useRef<WebSocket | null>(null)
  const [updates, setUpdates] = useState<any[]>([])
  const [progress, setProgress] = useState<Record<string, number>>({})
  
  useEffect(() => {
    if (!searchId) return
    
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    socketRef.current = new WebSocket(
      `${protocol}//${window.location.host}/api/v1/ws/logs/${searchId}`
    )
    
    socketRef.current.onmessage = (event) => {
      const message = JSON.parse(event.data)
      
      setUpdates(prev => [...prev, message])
      
      if (message.type === 'progress') {
        setProgress(prev => ({
          ...prev,
          [message.source]: message.count
        }))
      }
    }
    
    return () => {
      socketRef.current?.close()
    }
  }, [searchId])
  
  return { updates, progress }
}
```

---

## 🗄️ Database Models (SQLAlchemy)

```python
# app/models/search.py
from sqlalchemy import Column, String, Integer, DateTime, Text, JSON, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from datetime import datetime
import uuid

from app.db.session import Base

class Search(Base):
    __tablename__ = "searches"
    
    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    query = Column(String, nullable=False, index=True)
    sources = Column(JSON)  # ["arxiv", "ieee"]
    filters = Column(JSON)  # {"year_from": 2020, ...}
    source_options = Column(JSON, default=[])
    
    status = Column(String, default="pending")  # pending|running|completed|failed
    total_results = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    
    celery_task_id = Column(String, nullable=True)
    
    # Relationships
    articles = relationship("SearchArticle", back_populates="search", cascade="all, delete-orphan")
    
    created_at = Column(DateTime, server_default=func.now())
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

class Article(Base):
    __tablename__ = "articles"
    
    id = Column(Integer, primary_key=True)
    title = Column(String, nullable=False, index=True)
    link = Column(String, nullable=False, unique=True)
    doi = Column(String, nullable=True, index=True)
    description = Column(Text, nullable=True)
    date = Column(String, nullable=True)
    citation = Column(Integer, nullable=True)
    authors = Column(JSON, nullable=True)
    source = Column(String, nullable=False)
    
    created_at = Column(DateTime, server_default=func.now())

class SearchArticle(Base):
    __tablename__ = "search_articles"
    
    search_id = Column(String, ForeignKey("searches.id"), primary_key=True)
    article_id = Column(Integer, ForeignKey("articles.id"), primary_key=True)
    
    search = relationship("Search", back_populates="articles")
    article = relationship("Article")
```

---

## 🐳 Docker Compose

```yaml
version: '3.8'

services:
  # Frontend
  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    ports:
      - "3000:3000"
    environment:
      VITE_API_URL: http://localhost:8000
    depends_on:
      - backend

  # Backend
  backend:
    build:
      context: .
      dockerfile: docker/Dockerfile
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://user:password@postgres:5432/systematic_search
      REDIS_URL: redis://redis:6379
      DEBUG: "false"
    depends_on:
      - postgres
      - redis
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

  # Celery Worker
  celery:
    build:
      context: .
      dockerfile: docker/Dockerfile
    environment:
      DATABASE_URL: postgresql://user:password@postgres:5432/systematic_search
      REDIS_URL: redis://redis:6379
    depends_on:
      - redis
      - postgres
    command: celery -A app.tasks.celery_app worker --loglevel=info

  # PostgreSQL
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: user
      POSTGRES_PASSWORD: password
      POSTGRES_DB: systematic_search
    volumes:
      - postgres_data:/var/lib/postgresql/data
    ports:
      - "5432:5432"

  # Redis
  redis:
    image: redis:7-alpine
    ports:
      - "6379:6379"

volumes:
  postgres_data:
```

---

## 📋 Resumo de Implementação

| Layer | Tecnologia | Responsabilidade |
|-------|-----------|-----------------|
| **Frontend** | React + TypeScript + Tanstack Query | UI interativa |
| **API** | FastAPI + Pydantic | REST endpoints |
| **Async Jobs** | Celery + Redis | Long-running searches |
| **Database** | PostgreSQL | Persistência |
| **Realtime** | WebSocket | Logs em tempo real |
| **Scrapers** | Existentes (refatorados como Services) | Data collection |

---

## 🚀 Próximos Passos

1. **Backend Setup**
   - [ ] Criar estrutura de diretórios backend/
   - [ ] Configurar FastAPI + PostgreSQL
   - [ ] Implementar endpoints de search
   - [ ] Integrar Celery + Redis
   - [ ] WebSocket para logs realtime

2. **Frontend Setup**
   - [ ] Criar app React com Vite
   - [ ] Implementar SearchBuilder + SourceToggle
   - [ ] ResultsGrid com infinite scroll
   - [ ] Integração com API (Axios + React Query)

3. **Migration**
   - [ ] Refatorar ScraperService para ser reutilizável
   - [ ] Criar wrapper dos scrapers existentes
   - [ ] Testes de integração

4. **Deployment**
   - [ ] Docker Compose local
   - [ ] CI/CD (GitHub Actions)
   - [ ] Deploy na nuvem (Railway, Render, etc)

---

## 💡 Vantagens dessa Arquitetura

✅ **Modular**: Frontend e backend independentes  
✅ **Escalável**: Celery permite múltiplos workers  
✅ **Realtime**: WebSocket para UX real-time  
✅ **Type-safe**: TypeScript + Pydantic  
✅ **Reutilizável**: Scrapers já existem, só precisam ser refatorados  
✅ **Testável**: Separação clara de camadas  
✅ **Deployment**: Docker pronto para produção  

