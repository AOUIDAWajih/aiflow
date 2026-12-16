from fastapi.testclient import TestClient

from app.ingestion.chunking import chunk_text
from tests.conftest import auth_headers

FAQ = (
    "Livraison. Les commandes sont livrées sous 3 jours ouvrés en France métropolitaine. "
    "Les frais de port sont offerts dès 50 euros d'achat.\n"
    "Retours. Vous disposez de 30 jours pour retourner un article non utilisé. "
    "Le remboursement est effectué sous 5 jours après réception du colis."
)


def upload(client: TestClient, headers: dict[str, str], name: str, content: bytes) -> dict:
    r = client.post("/documents", files={"file": (name, content)}, headers=headers)
    assert r.status_code == 201
    return r.json()


def test_chunking_overlap() -> None:
    text = " ".join(f"mot{i}" for i in range(100))
    chunks = chunk_text(text, size=40, overlap=10)
    assert chunks[0].split()[-10:] == chunks[1].split()[:10]
    assert " ".join(chunks).count("mot99") >= 1
    assert chunk_text("") == []


def test_rag_answers_with_citation(client: TestClient) -> None:
    h = auth_headers(client)
    doc = upload(client, h, "faq.txt", FAQ.encode())
    assert doc["status"] == "indexed" and doc["chunks"] >= 1
    q = {"question": "Sous combien de jours est livrée ma commande ?"}
    r = client.post("/rag/ask", json=q, headers=h)
    body = r.json()
    assert body["answered"] is True
    assert "3 jours" in body["answer"]
    assert body["citations"][0]["filename"] == "faq.txt"


def test_rag_says_unknown_when_off_topic(client: TestClient) -> None:
    h = auth_headers(client)
    upload(client, h, "faq.txt", FAQ.encode())
    r = client.post("/rag/ask", json={"question": "Quelle est la capitale du Japon ?"}, headers=h)
    assert r.json()["answered"] is False


def test_rag_isolation_between_users(client: TestClient) -> None:
    a, b = auth_headers(client, "a@example.com"), auth_headers(client, "b@example.com")
    upload(client, a, "faq.txt", FAQ.encode())
    r = client.post("/rag/ask", json={"question": "Délai de livraison de la commande ?"}, headers=b)
    assert r.json()["answered"] is False
    assert r.json()["citations"] == []


def test_csv_and_delete_removes_vectors(client: TestClient) -> None:
    h = auth_headers(client)
    csv = b"produit,garantie\nAspirateur X,garantie de 24 mois\n"
    doc = upload(client, h, "produits.csv", csv)
    q = {"question": "Quelle est la garantie de l'aspirateur ?"}
    assert client.post("/rag/ask", json=q, headers=h).json()["answered"] is True
    client.delete(f"/documents/{doc['id']}", headers=h)
    assert client.post("/rag/ask", json=q, headers=h).json()["answered"] is False
