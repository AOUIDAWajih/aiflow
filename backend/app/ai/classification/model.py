import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, f1_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer

from app.ai.classification.dataset import EVAL_SET, Sample, generate_training_set
from app.ai.embeddings.base import get_embedder
from app.core.config import settings

_DEFAULT_ARTIFACTS = Path(__file__).resolve().parents[3] / "artifacts"
ARTIFACTS = Path(os.environ.get("AIFLOW_ARTIFACTS") or _DEFAULT_ARTIFACTS)
HEADS = ("category", "sentiment", "priority")


@dataclass
class Prediction:
    category: str
    sentiment: str
    priority: str
    confidence: float  # probabilité minimale parmi les trois têtes


def _kind() -> str:
    """`st` = embeddings Sentence Transformers ; `tfidf` = référence sans modèle pré-entraîné."""
    if settings.classifier_features in ("st", "tfidf"):
        return settings.classifier_features
    return "st" if settings.embedder == "st" else "tfidf"


def _embed(texts: list[str]) -> np.ndarray:
    return np.array(get_embedder().embed(list(texts)))


def _pipeline(kind: str) -> Pipeline:
    if kind == "st":
        features = FunctionTransformer(_embed)
    else:
        features = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, strip_accents="unicode")
    return Pipeline([("features", features), ("clf", LogisticRegression(max_iter=2000))])


def train(samples: list[Sample] | None = None, kind: str | None = None) -> dict[str, Pipeline]:
    samples = samples or generate_training_set()
    texts = [s["text"] for s in samples]
    models = {}
    for head in HEADS:
        pipe = _pipeline(kind or _kind())
        pipe.fit(texts, [s[head] for s in samples])  # type: ignore[literal-required]
        models[head] = pipe
    return models


def evaluate(models: dict[str, Pipeline]) -> dict[str, object]:
    texts = [s["text"] for s in EVAL_SET]
    report: dict[str, object] = {
        "features": _kind(),
        "n_eval": len(EVAL_SET),
        "eval_set": "écrit à la main, distinct des données d'entraînement (synthétiques)",
    }
    for head in HEADS:
        y = np.array([s[head] for s in EVAL_SET])  # type: ignore[literal-required]
        pred = models[head].predict(texts)
        report[head] = {
            "macro_f1": round(float(f1_score(y, pred, average="macro")), 3),
            "accuracy": round(float((pred == y).mean()), 3),
            "report": classification_report(y, pred, output_dict=True, zero_division=0),
        }
    return report


def save(models: dict[str, Pipeline], metrics: dict[str, object]) -> None:
    ARTIFACTS.mkdir(exist_ok=True)
    joblib.dump(models, ARTIFACTS / f"classifier-{_kind()}.joblib")
    out = ARTIFACTS / f"classifier-{_kind()}-metrics.json"
    out.write_text(json.dumps(metrics, indent=2, ensure_ascii=False))


@lru_cache
def _models() -> dict[str, Pipeline]:
    path = ARTIFACTS / f"classifier-{_kind()}.joblib"
    if path.exists():
        loaded: dict[str, Pipeline] = joblib.load(path)
        return loaded
    return train()  # entraînement rapide si aucun modèle sauvegardé


def reset_models() -> None:
    _models.cache_clear()


def predict(text: str) -> Prediction:
    models = _models()
    labels: dict[str, str] = {}
    confs: list[float] = []
    for head in HEADS:
        proba = models[head].predict_proba([text])[0]
        i = int(proba.argmax())
        labels[head] = str(models[head].classes_[i])
        confs.append(float(proba[i]))
    return Prediction(
        labels["category"], labels["sentiment"], labels["priority"], round(min(confs), 3)
    )


if __name__ == "__main__":
    # Ré-importer le module sous son vrai nom : sinon joblib enregistre `__main__._embed`,
    # introuvable quand l'API recharge le modèle.
    from app.ai.classification import model as real

    trained = real.train()
    metrics = real.evaluate(trained)
    real.save(trained, metrics)
    from app.core.tracking import log_run

    log_run(
        "classification",
        f"classifieur-{real._kind()}",
        params={"features": real._kind(), "n_eval": metrics["n_eval"], "eval_set": "manuel"},
        metrics={
            f"{h}_{m}": metrics[h][m]  # type: ignore[index]
            for h in HEADS
            for m in ("macro_f1", "accuracy")
        },
        artifacts=[real.ARTIFACTS / f"classifier-{real._kind()}-metrics.json"],
    )
    for h in HEADS:
        print(real._kind(), h, metrics[h]["macro_f1"], metrics[h]["accuracy"])  # type: ignore[index]
