from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.api.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import configure_logging, get_logger
from app.core.middleware import RequestLoggingMiddleware, setup_cors
from app.database.session import engine
from app.events.registry import register_all_subscribers

configure_logging()
logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    settings = get_settings()
    async with engine.begin() as conn:
        await conn.execute(text("create extension if not exists vector;"))
    logger.info("startup.db_connected", database_url_host=engine.url.host)
    register_all_subscribers()
    yield
    await engine.dispose()
    logger.info("shutdown.complete")


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(title="TrendSync AI Backend", version="0.1.0", lifespan=lifespan)

    setup_cors(app, settings.cors_origins_list)
    app.add_middleware(RequestLoggingMiddleware)

    app.include_router(api_router)

    @app.exception_handler(AppException)
    async def handle_app_exception(request: Request, exc: AppException) -> JSONResponse:
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})

    @app.get("/")
    async def root() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
