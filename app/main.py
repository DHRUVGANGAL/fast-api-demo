from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded

from app.api.v1.router import router as api_v1_router
from app.config.settings import settings
from app.core.exceptions import (
    AppException,
    app_exception_handler,
    rate_limit_exceeded_handler,
    unhandled_exception_handler,
    validation_exception_handler,
)
from app.core.limiter import limiter

from app.core.logging import configure_logging, get_logger
from app.db.init_db import close_db, init_db
from app.services.cache_service import cache_service
from app.services.cloudinary_service import init_cloudinary

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Manage startup and shutdown events for the application."""
    configure_logging(debug=settings.DEBUG)
    logger.info("Starting %s v%s …", settings.PROJECT_NAME, settings.VERSION)
    await init_db()
    await cache_service.connect()
    init_cloudinary()
    logger.info("Application ready.")

    yield

    logger.info("Shutting down…")
    await cache_service.disconnect()
    await close_db()
    logger.info("Goodbye.")


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.PROJECT_NAME,
        version=settings.VERSION,
        description=settings.DESCRIPTION,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.state.limiter = limiter

    @app.middleware("http")
    async def cache_request_body_middleware(request: Request, call_next):
        body = await request.body()

        async def receive():
            return {"type": "http.request", "body": body}

        req = Request(request.scope, receive=receive)
        req.state.body = body
        return await call_next(req)


    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.add_exception_handler(RateLimitExceeded, rate_limit_exceeded_handler)
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(RequestValidationError, validation_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)

    @app.get("/", tags=["Health"], summary="Root health check")
    async def root() -> JSONResponse:
        return JSONResponse(
            content={
                "status": "ok",
                "service": settings.PROJECT_NAME,
                "version": settings.VERSION,
            }
        )

    @app.get("/health", tags=["Health"], summary="Health check")
    async def health() -> JSONResponse:
        return JSONResponse(content={"status": "ok"})

    return app


app: FastAPI = create_app()
