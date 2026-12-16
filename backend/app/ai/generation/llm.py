import logging
import re
from dataclasses import dataclass

import httpx

from app.ai.embeddings.base import tokenize
from app.core.config import settings
from app.core.metrics import LLM_ERRORS

logger = logging.getLogger(__name__)


@dataclass
class Generation:
    text: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n", text) if len(s.strip()) > 15]


def extractive_answer(question: str, passages: list[str]) -> Generation:
    """Réponse sans LLM : les phrases les plus proches de la question, avec leur source [n]."""
    q = set(tokenize(question))
    scored: list[tuple[float, int, str]] = []
    for n, passage in enumerate(passages, start=1):
        for s in _sentences(passage):
            toks = set(tokenize(s))
            if toks:
                scored.append((len(q & toks) / len(q | toks), n, s))
    scored.sort(key=lambda t: t[0], reverse=True)
    best = [t for t in scored[:2] if t[0] > 0]
    if not best and passages:
        # Aucune phrase ne partage de mot-clé : la recherche sémantique a pourtant trouvé ce
        # passage, on renvoie sa phrase la plus proche plutôt que de ne rien répondre.
        first = _sentences(passages[0])[:1]
        best = [(0.0, 1, s) for s in first]
    return Generation(" ".join(f"{s} [{n}]" for _, n, s in best))


NO_ANSWER = "AUCUNE_REPONSE"

SYSTEM = (
    "Tu es l'assistant du support client. Réponds en français, uniquement à partir des "
    "extraits numérotés fournis. Cite chaque affirmation avec [n]. Si les extraits ne "
    f"contiennent pas la réponse, réponds exactement {NO_ANSWER} et rien d'autre."
)


def openai_answer(question: str, passages: list[str], history: str = "") -> Generation:
    context = "\n\n".join(f"[{n}] {p}" for n, p in enumerate(passages, start=1))
    user = f"Extraits :\n{context}\n\n{history}Question : {question}"
    body: dict[str, object] = {
        "model": settings.llm_model,
        "temperature": 0.1,
        "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}],
    }
    if "openrouter" in settings.openai_base_url:
        body["usage"] = {"include": True}  # OpenRouter renvoie alors le coût réel de l'appel
    r = httpx.post(
        f"{settings.openai_base_url}/chat/completions",
        headers={"Authorization": f"Bearer {settings.openai_api_key}"},
        json=body,
        timeout=60,
    )
    r.raise_for_status()
    data = r.json()
    usage = data.get("usage", {})
    pt, ct = int(usage.get("prompt_tokens", 0)), int(usage.get("completion_tokens", 0))
    if usage.get("cost") is not None:  # coût réel fourni par le fournisseur
        cost = float(usage["cost"])
    else:  # sinon estimation d'après les tarifs configurés
        cost = (pt * settings.price_in_per_mtok + ct * settings.price_out_per_mtok) / 1_000_000
    return Generation(data["choices"][0]["message"]["content"].strip(), pt, ct, cost)


def generate(question: str, passages: list[str], history: str = "") -> Generation:
    if settings.llm_provider == "openai" and settings.openai_api_key:
        try:
            return openai_answer(question, passages, history)
        except (httpx.HTTPError, KeyError, ValueError) as exc:
            # Panne, quota ou crédit épuisé : on dégrade vers la réponse sans LLM.
            LLM_ERRORS.labels(type(exc).__name__).inc()
            logger.warning("LLM indisponible, repli sur la réponse extractive : %s", exc)
    return extractive_answer(question, passages)
