import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.config import get_settings
from app.services.qdrant_service import ensure_collection, get_client

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Path(settings.upload_dir).mkdir(parents=True, exist_ok=True)
    cl = get_client()
    ensure_collection(cl)
    logger.info("Qdrant collection ready: %s", settings.qdrant_collection)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="Семантичний пошук (Angelyshe API)",
        description="REST API: завантаження документів, індексація в Qdrant, пошук.",
        version="1.0.0",
        lifespan=lifespan,
    )
    origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    @app.get("/", tags=["root"])
    async def root() -> dict:
        return {
            "service": "semantic-search",
            "docs": "/docs",
            "api": "/api/v1",
        }

    app.include_router(api_router, prefix="/api/v1")
    return app


app = create_app()
