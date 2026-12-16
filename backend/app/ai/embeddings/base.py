import hashlib
import math
import re
import unicodedata
from functools import lru_cache
from typing import Protocol

from app.core.config import settings


class Embedder(Protocol):
    dim: int

    def embed(self, texts: list[str]) -> list[list[float]]: ...


STOPWORDS = frozenset(
    "le la les un une des du de dans en et ou ou mais donc car ni que qui quoi dont quel quelle "
    "quels quelles est sont etre ete etait suis es sommes etes ai as avons avez ont avoir a au "
    "aux ce cet cette ces se sa son ses leur leurs mon ma mes ton ta tes notre votre nos vos "
    "je tu il elle on nous vous ils elles me te lui y ne pas plus par pour sur sous avec sans "
    "comment combien quand pourquoi bonjour merci svp si fait faire peut puis-je puis".split()
)


def tokenize(text: str) -> list[str]:
    """Minuscules, sans accents ni mots vides, mots de 2 lettres ou plus."""
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    words = [t for t in re.findall(r"[a-z0-9]{2,}", plain) if t not in STOPWORDS]
    return [_stem(w) for w in words]


def _stem(word: str) -> str:
    """Racinisation légère : pluriels et féminin (commandes -> command, livrees -> livr)."""
    if len(word) > 4 and word.endswith(("s", "x")):
        word = word[:-1]
    if len(word) > 4 and word.endswith(("e", "es")):
        word = word[:-1]
    return word


class HashEmbedder:
    """Embedding lexical déterministe (feature hashing de mots et de bigrammes).

    Sans modèle ni téléchargement : sert aux tests, à la CI et de base de comparaison
    face au modèle Sentence Transformers.
    """

    def __init__(self, dim: int = 384) -> None:
        self.dim = dim

    def _vec(self, text: str) -> list[float]:
        toks = tokenize(text)
        feats = toks + [f"{a}_{b}" for a, b in zip(toks, toks[1:], strict=False)]
        v = [0.0] * self.dim
        for f in feats:
            h = int.from_bytes(hashlib.blake2b(f.encode(), digest_size=8).digest(), "big")
            v[h % self.dim] += 1.0 if (h >> 63) & 1 else -1.0
        norm = math.sqrt(sum(x * x for x in v)) or 1.0
        return [x / norm for x in v]

    def embed(self, texts: list[str]) -> list[list[float]]:
        return [self._vec(t) for t in texts]


class SentenceTransformerEmbedder:
    """Modèle local multilingue (extra `ml`). Chargé à la première utilisation."""

    def __init__(self, model_name: str) -> None:
        from sentence_transformers import SentenceTransformer

        self._model = SentenceTransformer(model_name)
        self.dim = int(self._model.get_sentence_embedding_dimension() or 0)

    def embed(self, texts: list[str]) -> list[list[float]]:
        out = self._model.encode(texts, normalize_embeddings=True)
        return [list(map(float, row)) for row in out]


@lru_cache
def get_embedder() -> Embedder:
    if settings.embedder == "st":
        return SentenceTransformerEmbedder(settings.embedding_model)
    return HashEmbedder()
