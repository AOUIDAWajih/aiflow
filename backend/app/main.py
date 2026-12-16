from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import auth, documents, health, rag, tickets
from app.core.db import Base, engine
from app.models import User  # noqa: F401  (enregistre les tables)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    Base.metadata.create_all(engine)
    yield


app = FastAPI(title="AIFlow", version="0.1.0", lifespan=lifespan)
for r in (health.router, auth.router, documents.router, tickets.router, rag.router):
    app.include_router(r)
