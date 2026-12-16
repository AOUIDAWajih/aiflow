from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_stats_reflect_real_activity(client: TestClient) -> None:
    h = auth_headers(client)
    empty = client.get("/stats", headers=h).json()
    assert empty["tickets"]["total"] == 0 and empty["rag"]["questions"] == 0

    client.post("/documents", files={"file": ("faq.txt", b"La garantie dure 24 mois.")}, headers=h)
    client.post("/tickets", json={"subject": "Colis", "body": "Mon colis est perdu"}, headers=h)
    client.post("/rag/ask", json={"question": "Quelle est la durée de la garantie ?"}, headers=h)
    client.post("/rag/ask", json={"question": "Capitale du Japon ?"}, headers=h)

    s = client.get("/stats", headers=h).json()
    assert s["tickets"]["total"] == 1
    assert s["documents"]["total"] == 1 and s["documents"]["chunks"] >= 1
    assert s["rag"]["questions"] == 2
    assert s["rag"]["answer_rate"] == 0.5
    assert s["rag"]["latency_ms_p95"] > 0


def test_stats_are_per_user(client: TestClient) -> None:
    a, b = auth_headers(client, "a@example.com"), auth_headers(client, "b@example.com")
    client.post("/tickets", json={"subject": "x", "body": "problème de facture"}, headers=a)
    assert client.get("/stats", headers=b).json()["tickets"]["total"] == 0
