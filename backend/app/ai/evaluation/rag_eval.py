"""Évaluation du RAG : Recall@k, MRR, latence, abstention.

Lancer avec : python -m app.ai.evaluation.rag_eval
"""

import json
import os
import statistics
import time
from pathlib import Path

from app.ai.evaluation.corpus import DOCUMENTS, OFF_TOPIC, QUESTIONS
from app.ai.rag import pipeline, store
from app.core.config import settings
from app.core.tracking import log_run
from app.ingestion.chunking import chunk_text

OWNER = 1
ARTIFACTS = Path(__file__).resolve().parents[3] / "artifacts"


def _percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(p * (len(ordered) - 1))))]


def run(chunk_size: int = 60, overlap: int = 15) -> dict[str, object]:
    store.reset_client()
    for doc_id, (name, text) in enumerate(DOCUMENTS.items(), start=1):
        store.add_chunks(OWNER, doc_id, name, chunk_text(text, chunk_size, overlap))

    ranks: list[int | None] = []
    latencies: list[float] = []
    for question, span in QUESTIONS:
        t0 = time.perf_counter()
        hits = pipeline.retrieve(OWNER, question, k=5)
        latencies.append((time.perf_counter() - t0) * 1000)
        rank = next(
            (i for i, h in enumerate(hits, start=1) if span.lower() in h.text.lower()), None
        )
        ranks.append(rank)

    n = len(QUESTIONS)

    def recall(k: int) -> float:
        return round(sum(1 for r in ranks if r is not None and r <= k) / n, 3)

    answered_in_scope = sum(1 for q, _ in QUESTIONS if pipeline.ask(OWNER, q).answered)
    abstained_off = sum(1 for q in OFF_TOPIC if not pipeline.ask(OWNER, q).answered)

    return {
        "embedder": settings.embedder,
        "chunk_size_words": chunk_size,
        "n_questions": n,
        "n_off_topic": len(OFF_TOPIC),
        "recall@1": recall(1),
        "recall@3": recall(3),
        "recall@5": recall(5),
        "mrr": round(sum(1 / r for r in ranks if r) / n, 3),
        "retrieval_latency_ms_p50": round(statistics.median(latencies), 1),
        "retrieval_latency_ms_p95": round(_percentile(latencies, 0.95), 1),
        "answer_rate_in_scope": round(answered_in_scope / n, 3),
        "abstention_rate_off_topic": round(abstained_off / len(OFF_TOPIC), 3),
        "min_score": settings.min_score,
    }


if __name__ == "__main__":
    settings.qdrant_url = ""
    settings.llm_provider = "extractive"  # mesure du retrieval seul, reproductible
    result = run()
    ARTIFACTS.mkdir(exist_ok=True)
    (ARTIFACTS / f"rag_eval-{settings.embedder}.json").write_text(
        json.dumps(result, indent=2, ensure_ascii=False)
    )
    print(json.dumps(result, indent=2, ensure_ascii=False))
    log_run(
        "rag",
        f"rag-{settings.embedder}",
        params={
            "embedder": settings.embedder,
            "chunk_size_words": result["chunk_size_words"],
            "min_score": settings.min_score,
        },
        metrics={
            k: float(v)
            for k, v in result.items()
            if isinstance(v, int | float) and k not in ("chunk_size_words", "min_score")
        },
        artifacts=[ARTIFACTS / f"rag_eval-{settings.embedder}.json"],
    )
    floor = os.environ.get("EVAL_MIN_RECALL5")
    if floor and float(result["recall@5"]) < float(floor):  # type: ignore[arg-type]
        raise SystemExit(f"Recall@5 {result['recall@5']} < seuil {floor} : évaluation échouée")
