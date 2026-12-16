import time
from dataclasses import dataclass, field

from app.ai.embeddings.base import tokenize
from app.ai.generation.llm import NO_ANSWER, Generation, generate
from app.ai.rag import store
from app.ai.rag.store import Hit
from app.core.config import settings

NOT_FOUND = "Je n'ai pas trouvé la réponse dans vos documents."


@dataclass
class RagResult:
    answer: str
    answered: bool
    citations: list[Hit] = field(default_factory=list)
    latency_ms: float = 0.0
    generation: Generation = field(default_factory=lambda: Generation(""))


def rerank(query: str, hits: list[Hit]) -> list[Hit]:
    """Re-classement léger : 70 % similarité vectorielle + 30 % recouvrement de mots."""
    q = set(tokenize(query))
    if not q:
        return hits

    def score(h: Hit) -> float:
        overlap = len(q & set(tokenize(h.text))) / len(q)
        return 0.7 * h.score + 0.3 * overlap

    ranked = sorted(hits, key=score, reverse=True)
    for h in ranked:
        h.score = round(score(h), 4)
    return ranked


def retrieve(owner_id: int, query: str, k: int | None = None) -> list[Hit]:
    hits = store.search(owner_id, query, limit=settings.retrieve_candidates)
    return rerank(query, hits)[: k or settings.retrieve_k]


def ask(owner_id: int, question: str, history: str = "") -> RagResult:
    start = time.perf_counter()
    hits = retrieve(owner_id, question)
    if not hits or hits[0].score < settings.min_score:
        return RagResult(NOT_FOUND, False, [], (time.perf_counter() - start) * 1000)
    gen = generate(question, [h.text for h in hits], history)
    answered = bool(gen.text.strip()) and NO_ANSWER not in gen.text
    return RagResult(
        gen.text if answered else NOT_FOUND,
        answered,
        hits,
        (time.perf_counter() - start) * 1000,
        gen,
    )
