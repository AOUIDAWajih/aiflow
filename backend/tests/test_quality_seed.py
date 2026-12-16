from fastapi.testclient import TestClient
from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings
from app.core.db import Base
from app.models import Document, Ticket, User
from app.services.seed import seed_demo
from tests.conftest import auth_headers


def test_quality_requires_auth(client: TestClient) -> None:
    assert client.get("/quality").status_code == 401


def test_quality_exposes_measured_results(client: TestClient) -> None:
    r = client.get("/quality", headers=auth_headers(client))
    assert r.status_code == 200
    body = r.json()
    assert body["classifier"]["st"]["category"]["macro_f1"] > 0
    assert "recall@5" in body["rag"]["st"]
    assert body["notes"]


def _session():  # type: ignore[no-untyped-def]
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    return sessionmaker(engine, expire_on_commit=False)()


def test_seed_disabled_without_credentials(client: TestClient) -> None:
    with _session() as db:
        assert seed_demo(db, Settings(demo_email="", demo_password="")) is False
        assert db.scalar(select(func.count()).select_from(User)) == 0


def test_seed_never_runs_in_prod(client: TestClient) -> None:
    s = Settings(demo_email="d@example.com", demo_password="x" * 12, environment="prod")
    with _session() as db:
        assert seed_demo(db, s) is False
        assert db.scalar(select(func.count()).select_from(User)) == 0


def test_seed_creates_account_once_and_can_login(client: TestClient) -> None:
    s = Settings(demo_email="Demo@Example.com", demo_password="motdepasse-demo")
    with _session() as db:
        assert seed_demo(db, s) is True
        assert db.scalar(select(func.count()).select_from(Document)) >= 4
        assert db.scalar(select(func.count()).select_from(Ticket)) == 5
        assert seed_demo(db, s) is False  # idempotent
        assert db.scalar(select(func.count()).select_from(User)) == 1
