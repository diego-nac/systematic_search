"""
FastAPI Application - Main Entry Point
"""

import os
import logging
from contextlib import asynccontextmanager
from datetime import datetime

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.database.database import init_db
from backend.schemas.search import HealthResponse
from backend.app.api.v1.search import router as search_router

# Configurar logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# ============================================================================
# LIFESPAN - Startup/Shutdown
# ============================================================================


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Gerenciar startup e shutdown da aplicação
    """
    # Startup
    logger.info("🚀 Starting Systematic Search API...")
    init_db()
    logger.info("✅ Database initialized")

    yield

    # Shutdown
    logger.info("🛑 Shutting down...")


# ============================================================================
# APP INITIALIZATION
# ============================================================================

app = FastAPI(
    title="Systematic Search API",
    description="Multi-source academic paper scraper with FastAPI",
    version="0.2.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# ============================================================================
# MIDDLEWARE
# ============================================================================

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Request logging
@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info(f"{request.method} {request.url.path}")
    response = await call_next(request)
    logger.info(f"{request.method} {request.url.path} - {response.status_code}")
    return response


# ============================================================================
# ROUTES
# ============================================================================


# Health check
@app.get("/health", response_model=HealthResponse, tags=["health"])
def health_check():
    """Health check do servidor"""
    return HealthResponse(
        status="healthy",
        version="0.2.0",
        database="sqlite",
        environment=os.getenv("ENVIRONMENT", "development"),
    )


# Root
@app.get("/", tags=["root"])
def root():
    """Root endpoint com informações da API"""
    return {
        "name": "Systematic Search API",
        "version": "0.2.0",
        "description": "Multi-source academic paper scraper",
        "docs": "/docs",
        "redoc": "/redoc",
        "health": "/health",
        "sources": [
            "arxiv",
            "ieee",
            "springer",
            "sciencedirect",
            "google_scholar",
            "semantic_scholar",
            "capes",
        ],
    }


# Include routers
app.include_router(search_router)

# ============================================================================
# ERROR HANDLERS
# ============================================================================


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handler global para exceções não tratadas"""
    logger.error(f"❌ Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "timestamp": datetime.utcnow().isoformat(),
        },
    )


# ============================================================================
# SERVE STATIC FILES (opcional)
# ============================================================================

# Se tiver arquivos estáticos (uploads, exports, etc)
os.makedirs("exports", exist_ok=True)

try:
    app.mount("/exports", StaticFiles(directory="exports"), name="exports")
except Exception as e:
    logger.warning(f"Could not mount exports directory: {e}")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    import uvicorn

    port = int(os.getenv("PORT", 8000))
    env = os.getenv("ENVIRONMENT", "development")

    uvicorn.run(
        "backend.app.main:app",
        host="0.0.0.0",
        port=port,
        reload=(env == "development"),
        log_level="info",
    )
