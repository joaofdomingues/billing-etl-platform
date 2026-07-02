from collections.abc import Generator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from sqlalchemy.orm import Session

from billing_etl.infrastructure.config.settings import get_settings
from billing_etl.infrastructure.database.session import get_session_factory
from billing_etl.infrastructure.logging.setup import configure_logging
from billing_etl.presentation.api.routers import customers, etl, generation, health, metrics


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings)
    logger.info("Starting Billing ETL API", env=settings.app_env)
    yield
    logger.info("Shutting down Billing ETL API")


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Billing ETL Platform",
        description="Production-ready billing data platform with ETL and SaaS metrics",
        version="0.1.0",
        docs_url="/docs",
        redoc_url="/redoc",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if not settings.is_production else [],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(health.router, prefix="/api/v1", tags=["health"])
    app.include_router(customers.router, prefix="/api/v1", tags=["customers"])
    app.include_router(metrics.router, prefix="/api/v1", tags=["metrics"])
    app.include_router(generation.router, prefix="/api/v1", tags=["generation"])
    app.include_router(etl.router, prefix="/api/v1", tags=["etl"])

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled exception", path=request.url.path)
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal server error"},
        )

    return app


app = create_app()


def get_db() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()


def run() -> None:
    import uvicorn

    settings = get_settings()
    uvicorn.run(
        "billing_etl.presentation.api.main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_debug,
    )
