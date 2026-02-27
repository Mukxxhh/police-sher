"""
FastAPI application entry point for Police Assistant System.
"""

import asyncio
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.encoders import jsonable_encoder
import structlog

from app.config import settings
from app.api.routes import auth, cases, query, documents, voice, activities, admin, zones, updates, summarize
from app.api.middleware.auth import AuthMiddleware
from app.api.middleware.rate_limit import RateLimitMiddleware
from app.api.middleware.audit import AuditMiddleware
from app.core.security import setup_encryption
from app.core.audit import init_audit_logger


logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan handler for startup and shutdown events."""

    # Startup
    logger.info("Starting Police Assistant API", version=settings.APP_VERSION)

    # Initialize encryption
    setup_encryption()

    # Initialize audit logger
    init_audit_logger()

    # Initialize database connection pool
    from app.dependencies import init_db
    await init_db()

    # Initialize Redis connection
    from app.dependencies import init_redis
    await init_redis()

    # Initialize Qdrant collection
    from app.services.embeddings.vector_store import VectorStore
    vector_store = VectorStore()
    await vector_store.create_collection()

    logger.info("Police Assistant API started successfully")

    yield

    # Shutdown
    logger.info("Shutting down Police Assistant API")

    # Close database connections
    from app.dependencies import close_db
    await close_db()

    # Close Redis connection
    from app.dependencies import close_redis
    await close_redis()

    logger.info("Police Assistant API shutdown complete")


# Create FastAPI application
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="""
    Secure AI Police Assistant System API

    Enterprise-grade law enforcement AI assistant with:
    - Local LLM processing (Ollama)
    - Multi-modal input (voice, text, documents)
    - RAG-based self-learning
    - Zone-based case management
    - CCTV integration
    - Air-gapped operation support
    """,
    docs_url="/api/docs" if settings.DEBUG else None,
    redoc_url="/api/redoc" if settings.DEBUG else None,
    openapi_url="/api/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)


# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-RateLimit-Remaining"],
)

# Trusted host middleware (production)
if settings.ENVIRONMENT == "production":
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["localhost", "*.police.gov.in", "*.internal"],
    )

# Custom middleware
app.add_middleware(RateLimitMiddleware)
app.add_middleware(AuditMiddleware)
app.add_middleware(AuthMiddleware)


# Exception handlers
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Global exception handler for unhandled errors."""
    logger.error(
        "Unhandled exception",
        error=str(exc),
        path=request.url.path,
        method=request.method,
        exc_info=True,
    )
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "Internal server error"},
    )


@app.exception_handler(ValueError)
async def value_error_handler(request: Request, exc: ValueError) -> JSONResponse:
    """Handle validation errors."""
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content={"detail": str(exc)},
    )


# Health check endpoint
@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "version": settings.APP_VERSION,
        "environment": settings.ENVIRONMENT,
    }


@app.get("/", tags=["Root"])
async def root() -> dict:
    """Root endpoint with API information."""
    return {
        "name": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "docs": "/api/docs" if settings.DEBUG else "Disabled in production",
    }


# Include API routers
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Authentication"])
app.include_router(cases.router, prefix="/api/v1/cases", tags=["Cases"])
app.include_router(query.router, prefix="/api/v1/query", tags=["Query"])
app.include_router(documents.router, prefix="/api/v1/documents", tags=["Documents"])
app.include_router(voice.router, prefix="/api/v1/voice", tags=["Voice"])
app.include_router(activities.router, prefix="/api/v1/activities", tags=["Activities"])
app.include_router(admin.router, prefix="/api/v1/admin", tags=["Admin"])
app.include_router(zones.router, prefix="/api/v1/zones", tags=["Zones"])
app.include_router(updates.router, prefix="/api/v1/updates", tags=["Updates"])
app.include_router(summarize.router, prefix="/api/v1/summarize", tags=["Summarization"])


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host=settings.HOST,
        port=settings.PORT,
        workers=settings.WORKERS if settings.ENVIRONMENT == "production" else 1,
        reload=settings.DEBUG,
    )