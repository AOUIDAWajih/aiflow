"""Évaluation de bout en bout avec un vrai LLM : fidélité, exactitude, citations, coût, latence.

Un second appel LLM (« juge ») compare chaque réponse aux passages fournis. Limite : le juge est un
LLM, et par défaut le même modèle que celui qui répond ; ses verdicts sont une estimation.

Lancer avec : python -m app.ai.evaluation.llm_eval   (nécessite LLM_PROVIDER=openai et une clé)
"""

import json
import re
import statistics
from pathlib import Path

import httpx

from app.ai.evaluation.corpus import DOCUMENTS, OFF_TOPIC, QUESTIONS
from app.ai.rag import pipeline, store
from app.core.config import settings
from app.core.tracking import log_run
from app.ingestion.chunking import chunk_text

OWNER = 1
ARTIFACTS = Path(__file__).resolve().parents[3] / "artifacts"

JUDGE_PROMPT = """Tu es un évaluateur strict. Voici des extraits, une question, une réponse et
l'information attendue.
Extraits :
{context}

Question : {question}
Réponse à évaluer : {answer}
Information attendue (doit apparaître dans la réponse) : « {expected} »

Réponds UNIQUEMENT par un JSON : {{"faithful": true|false, "correct": true|false}}
- faithful : true si TOUTES les affirmations de la réponse sont soutenues par les extraits.
- correct : true si la réponse contient l'information attendue (même reformulée)."""


def judge(
    question: str, answer: str, passages: list[str], expected: str
) -> tuple[bool, bool, float]:
    context = "\n\n".join(f"[{i}] {p}" for i, p in enumerate(passages, start=1))
    body: dict[str, object] = {
        "model": settings.llm_model,
        "temperature": 0,
        "messages": [
            {
                "role": "user",
                "content": JUDGE_PROMPT.format(
                    context=context, question=question, answer=answer, expected=expected
                ),
            }
        ],
    }
    if "openrouter" in settings.openai_base_url:
        body["usage"] = {"include": True}
    r = httpx.post(
        f"{settings.openai_base_url}/chat/completions",
        headers={"Authorization": f"Bearer {settings.openai_api_key}"},
        json=body,
        timeout=60,
    )
    r.raise_for_status()
    data = r.json()
    match = re.search(r"\{.*?\}", data["choices"][0]["message"]["content"], re.S)
    verdict = json.loads(match.group(0)) if match else {}
    cost = float(data.get("usage", {}).get("cost") or 0.0)
    return bool(verdict.get("faithful")), bool(verdict.get("correct")), cost


def _percentile(values: list[float], p: float) -> float:
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(round(p * (len(ordered) - 1))))]


def run() -> dict[str, object]:
    settings.qdrant_url = ""
    store.reset_client()
    for doc_id, (name, text) in enumerate(DOCUMENTS.items(), start=1):
        store.add_chunks(OWNER, doc_id, name, chunk_text(text, 60, 15))

    faithful = correct = cited = answered = 0
    latencies: list[float] = []
    answer_cost = judge_cost = 0.0
    failures: list[dict[str, str]] = []
    for question, expected in QUESTIONS:
        res = pipeline.ask(OWNER, question)
        latencies.append(res.latency_ms)
        answer_cost += res.generation.cost_usd
        if not res.answered:
            failures.append({"question": question, "problem": "pas de réponse"})
            continue
        answered += 1
        cited += bool(re.search(r"\[\d+\]", res.answer))
        f, c, jc = judge(question, res.answer, [h.text for h in res.citations], expected)
        judge_cost += jc
        faithful += f
        correct += c
        if not (f and c):
            failures.append(
                {"question": question, "problem": f"fidèle={f} exacte={c}", "réponse": res.answer}
            )

    abstained = sum(1 for q in OFF_TOPIC if not pipeline.ask(OWNER, q).answered)
    n = len(QUESTIONS)
    return {
        "llm_model": settings.llm_model,
        "embedder": settings.embedder,
        "n_questions": n,
        "n_off_topic": len(OFF_TOPIC),
        "answer_rate": round(answered / n, 3),
        "faithfulness": round(faithful / max(answered, 1), 3),
        "correctness": round(correct / n, 3),
        "citation_rate": round(cited / max(answered, 1), 3),
        "abstention_rate_off_topic": round(abstained / len(OFF_TOPIC), 3),
        "latency_ms_p50": round(statistics.median(latencies), 1),
        "latency_ms_p95": round(_percentile(latencies, 0.95), 1),
        "cost_usd_per_answer": round(answer_cost / max(answered, 1), 6),
        "cost_usd_judge_total": round(judge_cost, 6),
        "judge": "même modèle que la génération (estimation, pas une vérité terrain)",
        "failures": failures,
    }


if __name__ == "__main__":
    if settings.llm_provider != "openai" or not settings.openai_api_key:
        raise SystemExit("Configurer LLM_PROVIDER=openai et OPENAI_API_KEY pour cette évaluation.")
    result = run()
    ARTIFACTS.mkdir(exist_ok=True)
    out = ARTIFACTS / f"llm_eval-{settings.llm_model.replace('/', '_')}.json"
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    log_run(
        "llm",
        f"llm-{settings.llm_model}",
        params={"llm_model": settings.llm_model, "embedder": settings.embedder},
        metrics={
            k: float(v)
            for k, v in result.items()
            if isinstance(v, int | float)
        },
        artifacts=[out],
    )
