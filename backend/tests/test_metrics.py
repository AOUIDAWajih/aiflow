from fastapi.testclient import TestClient

from tests.conftest import auth_headers


def test_metrics_endpoint_exposes_business_and_http_metrics(client: TestClient) -> None:
    h = auth_headers(client)
    client.post("/rag/ask", json={"question": "Capitale du Japon ?"}, headers=h)
    body = client.get("/metrics").text
    assert "aiflow_http_request_duration_seconds_count" in body
    assert 'aiflow_rag_questions_total{answered="false"}' in body
    assert 'route="/rag/ask"' in body
