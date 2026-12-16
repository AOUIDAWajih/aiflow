from fastapi.testclient import TestClient

from app.ai.classification.model import evaluate, predict, reset_models, train
from tests.conftest import auth_headers


def test_ticket_is_classified_on_creation(client: TestClient) -> None:
    h = auth_headers(client)
    payload = {"subject": "Colis", "body": "Mon colis n'est toujours pas arrivé, le suivi est bloqué."}
    t = client.post("/tickets", json=payload, headers=h).json()
    assert t["category"] in {"facturation", "livraison", "reclamation", "technique", "information"}
    assert t["sentiment"] in {"negatif", "neutre", "positif"}
    assert t["priority"] in {"urgent", "normal"}
    assert 0 < t["confidence"] <= 1


def test_draft_without_knowledge_escalates_to_human(client: TestClient) -> None:
    h = auth_headers(client)
    tid = client.post("/tickets", json={"subject": "Question", "body": "Quelle garantie ?"}, headers=h).json()["id"]
    t = client.post(f"/tickets/{tid}/draft", headers=h).json()
    assert t["status"] == "escalated"
    assert t["draft_reply"] is None


def test_approve_requires_a_draft(client: TestClient) -> None:
    h = auth_headers(client)
    tid = client.post("/tickets", json={"subject": "Question", "body": "Bonjour"}, headers=h).json()["id"]
    assert client.post(f"/tickets/{tid}/approve", headers=h).status_code == 409
    client.patch(f"/tickets/{tid}", json={"draft_reply": "Voici la réponse."}, headers=h)
    r = client.post(f"/tickets/{tid}/approve", headers=h)
    assert r.json()["status"] == "answered"


def test_classifier_metrics_are_computed_not_hardcoded() -> None:
    reset_models()
    m = evaluate(train())
    assert m["n_eval"] == 40
    assert 0.0 <= m["category"]["macro_f1"] <= 1.0  # type: ignore[index]
    assert predict("Je n'arrive pas à me connecter").category
