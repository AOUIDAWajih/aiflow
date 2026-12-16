import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import auth, documents, health, quality, rag, stats, tickets
from app.core.config import settings
from app.core.db import Base, SessionLocal, engine
from app.core.hardening import check_production_settings
from app.core.metrics import setup_metrics
from app.models import User  # noqa: F401  (enregistre les tables)
from app.services.seed import seed_demo


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    check_production_settings(settings)
    Base.metadata.create_all(engine)
    try:
        with SessionLocal() as db:
            seed_demo(db, settings)
    except Exception:
        logging.getLogger("aiflow").exception("Création du compte de démonstration impossible")
    yield


app = FastAPI(title="AIFlow", version="0.1.0", lifespan=lifespan)
setup_metrics(app)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins.split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)
for r in (
    health.router,
    auth.router,
    documents.router,
    tickets.router,
    rag.router,
    stats.router,
    quality.router,
):
    app.include_router(r)
