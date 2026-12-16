"""Page « Qualité IA » : résultats d'évaluation mesurés (fichiers committés)."""

import json
from pathlib import Path
from typing import Any

from fastapi import APIRouter

from app.api.deps import CurrentUser
from app.core.config import settings

router = APIRouter(prefix="/quality", tags=["quality"])
ARTIFACTS = Path(__file__).resolve().parents[2] / "artifacts"


def _load(name: str) -> Any | None:
    path = ARTIFACTS / name
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("")
def quality(_: CurrentUser) -> dict[str, Any]:
    llm = sorted(ARTIFACTS.glob("llm_eval-*.json"))
    return {
        "classifier": {
            "tfidf": _load("classifier-tfidf-metrics.json"),
            "st": _load("classifier-st-metrics.json"),
        },
        "rag": {"hash": _load("rag_eval-hash.json"), "st": _load("rag_eval-st.json")},
        "llm": {
            p.stem.removeprefix("llm_eval-"): json.loads(p.read_text(encoding="utf-8")) for p in llm
        },
        "loadtest": _load("loadtest.json"),
        "active": {
            "embedder": settings.embedder,
            "llm_provider": settings.llm_provider,
            "llm_model": settings.llm_model,
        },
        "notes": [
            "Jeu d'évaluation du classifieur : 40 messages écrits à la main, jamais utilisés pour l'entraînement.",
            "Données d'entraînement synthétiques : les scores ne se transfèrent pas tels quels à de vrais tickets.",
            "Corpus RAG : documents fictifs d'une boutique ; petit volume, donc résultats indicatifs.",
        ],
    }
