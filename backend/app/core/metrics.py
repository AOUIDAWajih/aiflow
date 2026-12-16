import time
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

HTTP_LATENCY = Histogram(
    "aiflow_http_request_duration_seconds",
    "Latence des requêtes HTTP",
    ["method", "route", "status"],
)
RAG_QUESTIONS = Counter("aiflow_rag_questions_total", "Questions posées au RAG", ["answered"])
RAG_LATENCY = Histogram(
    "aiflow_rag_latency_seconds",
    "Latence du pipeline RAG (recherche + génération)",
    buckets=(0.005, 0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
)
LLM_COST = Counter("aiflow_llm_cost_usd_total", "Coût cumulé des appels LLM (USD)")
LLM_ERRORS = Counter(
    "aiflow_llm_errors_total", "Appels LLM en échec (repli sur la réponse extractive)", ["type"]
)
TICKETS_ESCALATED =Counter("aiflow_tickets_escalated_total", "Tickets transmis à un humain")


def setup_metrics(app: FastAPI) -> None:
    @app.middleware("http")
    async def track(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        start = time.perf_counter()
        response = await call_next(request)
        route = request.scope.get("route")
        path = getattr(route, "path", "inconnu")  # modèle de route : évite l'explosion de labels
        HTTP_LATENCY.labels(request.method, path, str(response.status_code)).observe(
            time.perf_counter() - start
        )
        return response

    @app.get("/metrics", include_in_schema=False)
    def metrics() -> Response:
        return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
