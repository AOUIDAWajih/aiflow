import uuid
from dataclasses import dataclass
from functools import lru_cache

from qdrant_client import QdrantClient
from qdrant_client.models import (
    Distance,
    FieldCondition,
    Filter,
    FilterSelector,
    MatchValue,
    PointStruct,
    VectorParams,
)

from app.ai.embeddings.base import get_embedder
from app.core.config import settings

COLLECTION = "chunks"


@dataclass
class Hit:
    document_id: int
    filename: str
    chunk_index: int
    text: str
    score: float


@lru_cache
def _client() -> QdrantClient:
    if settings.qdrant_url:
        client = QdrantClient(url=settings.qdrant_url)
    else:
        client = QdrantClient(":memory:")
    if not client.collection_exists(COLLECTION):
        client.create_collection(
            COLLECTION,
            vectors_config=VectorParams(size=get_embedder().dim, distance=Distance.COSINE),
        )
    return client


def reset_client() -> None:
    _client.cache_clear()


def _owner_filter(owner_id: int, document_id: int | None = None) -> Filter:
    must = [FieldCondition(key="owner_id", match=MatchValue(value=owner_id))]
    if document_id is not None:
        must.append(FieldCondition(key="document_id", match=MatchValue(value=document_id)))
    return Filter(must=list(must))


def add_chunks(owner_id: int, document_id: int, filename: str, chunks: list[str]) -> int:
    if not chunks:
        return 0
    vectors = get_embedder().embed(chunks)
    points = [
        PointStruct(
            id=str(uuid.uuid4()),
            vector=vec,
            payload={
                "owner_id": owner_id,
                "document_id": document_id,
                "filename": filename,
                "chunk_index": i,
                "text": text,
            },
        )
        for i, (text, vec) in enumerate(zip(chunks, vectors, strict=True))
    ]
    _client().upsert(COLLECTION, points=points)
    return len(points)


def delete_document(owner_id: int, document_id: int) -> None:
    _client().delete(
        COLLECTION, points_selector=FilterSelector(filter=_owner_filter(owner_id, document_id))
    )


def search(owner_id: int, query: str, limit: int = 20) -> list[Hit]:
    """Recherche sémantique, toujours limitée aux documents du propriétaire."""
    vec = get_embedder().embed([query])[0]
    res = _client().query_points(
        COLLECTION, query=vec, query_filter=_owner_filter(owner_id), limit=limit, with_payload=True
    )
    hits = []
    for p in res.points:
        pl = p.payload or {}
        hits.append(
            Hit(
                document_id=int(pl["document_id"]),
                filename=str(pl["filename"]),
                chunk_index=int(pl["chunk_index"]),
                text=str(pl["text"]),
                score=float(p.score),
            )
        )
    return hits
