import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings
from app.core.hardening import check_production_settings, login_limiter
from tests.conftest import auth_headers


def test_production_refuses_default_or_weak_secrets() -> None:
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        check_production_settings(Settings(environment="prod", jwt_secret="change-me"))
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        check_production_settings(Settings(environment="prod", jwt_secret="change-me-" + "x" * 40))
    with pytest.raises(RuntimeError, match="PostgreSQL"):
        strong = "k9Zq2vXr7LmP4tWc8YbN1dHf6GjS3aEu"
        check_production_settings(
            Settings(environment="prod", jwt_secret=strong, database_url="postgresql://u:change-me@h/d")
        )


def test_production_accepts_strong_secret_and_dev_is_lenient() -> None:
    check_production_settings(
        Settings(
            environment="prod",
            jwt_secret="k9Zq2vXr7LmP4tWc8YbN1dHf6GjS3aEu",
            database_url="postgresql://aiflow:Xk82vQ@db/aiflow",
        )
    )
    check_production_settings(Settings(environment="dev"))


def test_login_is_blocked_after_repeated_failures(client: TestClient) -> None:
    login_limiter._failures.clear()
    auth_headers(client, "victim@example.com")
    bad = {"username": "victim@example.com", "password": "mauvais-mot-de-passe"}
    codes = [client.post("/auth/login", data=bad).status_code for _ in range(5)]
    assert codes == [401] * 5
    assert client.post("/auth/login", data=bad).status_code == 429
    good = {"username": "victim@example.com", "password": "motdepasse1"}
    assert client.post("/auth/login", data=good).status_code == 429  # même le bon mot de passe
    login_limiter._failures.clear()
    assert client.post("/auth/login", data=good).status_code == 200


def test_requests_without_token_are_rejected(client: TestClient) -> None:
    for path in ("/tickets", "/documents", "/stats", "/auth/me"):
        assert client.get(path).status_code == 401
    assert client.post("/rag/ask", json={"question": "bonjour"}).status_code == 401
