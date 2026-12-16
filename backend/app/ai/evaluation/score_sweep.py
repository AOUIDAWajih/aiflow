"""Distribution des scores de recherche (questions pertinentes vs hors sujet) pour fixer min_score.

Lancer avec : python -m app.ai.evaluation.score_sweep
"""

from app.ai.evaluation.corpus import DOCUMENTS, OFF_TOPIC, QUESTIONS
from app.ai.rag import pipeline, store
from app.core.config import settings
from app.ingestion.chunking import chunk_text


def main() -> None:
    settings.qdrant_url = ""
    store.reset_client()
    for doc_id, (name, text) in enumerate(DOCUMENTS.items(), start=1):
        store.add_chunks(1, doc_id, name, chunk_text(text, 60, 15))
    pos = sorted(pipeline.retrieve(1, q, k=1)[0].score for q, _ in QUESTIONS)
    neg = sorted(pipeline.retrieve(1, q, k=1)[0].score for q in OFF_TOPIC)
    print(f"embedder={settings.embedder}")
    print("pertinentes (min..max):", pos[0], "..", pos[-1], "| 3 plus bas:", pos[:3])
    print("hors sujet  (min..max):", neg[0], "..", neg[-1], "| tous:", neg)
    print(f"{'seuil':>6} {'repond pertinent':>17} {'abstient hors sujet':>20}")
    for t in (0.1, 0.15, 0.2, 0.25, 0.3, 0.35, 0.4, 0.45, 0.5):
        r = sum(s >= t for s in pos) / len(pos)
        a = sum(s < t for s in neg) / len(neg)
        print(f"{t:>6} {r:>17.2f} {a:>20.2f}")


if __name__ == "__main__":
    main()
