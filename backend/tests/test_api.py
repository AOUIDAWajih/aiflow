from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_auth_flow(client: TestClient) -> None:
    h = auth_headers(client)
    assert client.get("/auth/me", headers=h).json()["email"] == "a@example.com"
    assert client.get("/auth/me").status_code == 401
    dup = client.post("/auth/register", json={"email": "a@example.com", "password": "motdepasse1"})
    assert dup.status_code == 409
    bad = client.post("/auth/login", data={"username": "a@example.com", "password": "mauvais123"})
    assert bad.status_code == 401


def test_tickets_crud_and_isolation(client: TestClient) -> None:
    a, b = auth_headers(client, "a@example.com"), auth_headers(client, "b@example.com")
    payload = {"subject": "Colis", "body": "Où est ma commande ?"}
    t = client.post("/tickets", json=payload, headers=a)
    assert t.status_code == 201
    tid = t.json()["id"]
    assert client.get(f"/tickets/{tid}", headers=b).status_code == 404
    assert client.get("/tickets", headers=b).json() == []
    r = client.patch(f"/tickets/{tid}", json={"status": "closed"}, headers=a)
    assert r.json()["status"] == "closed"
    assert client.patch(f"/tickets/{tid}", json={"status": "nope"}, headers=a).status_code == 422
    assert client.delete(f"/tickets/{tid}", headers=a).status_code == 204


def test_documents_upload_and_isolation(client: TestClient) -> None:
    a, b = auth_headers(client, "a@example.com"), auth_headers(client, "b@example.com")
    files = {"file": ("faq.txt", b"Livraison sous 3 jours.")}
    r = client.post("/documents", files=files, headers=a)
    assert r.status_code == 201
    did = r.json()["id"]
    assert client.get(f"/documents/{did}", headers=b).status_code == 404
    bad = client.post("/documents", files={"file": ("x.exe", b"zz")}, headers=a)
    assert bad.status_code == 415
    assert client.delete(f"/documents/{did}", headers=a).status_code == 204
