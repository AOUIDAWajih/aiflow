from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.ai.rag.store import reset_client
from app.core.config import settings
from app.core.db import Base, get_db
from app.core.hardening import login_limiter
from app.main import app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    maker = sessionmaker(engine, expire_on_commit=False)

    def override() -> Iterator:
        with maker() as s:
            yield s

    app.dependency_overrides[get_db] = override
    settings.upload_dir = str(tmp_path)
    settings.qdrant_url = ""  # Qdrant en mémoire, quel que soit le .env
    settings.embedder = "hash"
    settings.llm_provider = "extractive"
    settings.min_score = 0.12  # échelle des scores de l'embedder `hash`
    reset_client()
    login_limiter._failures.clear()
    yield TestClient(app)
    app.dependency_overrides.clear()


def auth_headers(client: TestClient, email: str = "a@example.com") -> dict[str, str]:
    client.post("/auth/register", json={"email": email, "password": "motdepasse1"})
    r = client.post("/auth/login", data={"username": email, "password": "motdepasse1"})
    return {"Authorization": f"Bearer {r.json()['access_token']}"}
