from sqlalchemy.orm import Session

from app.ai.rag import store
from app.ingestion.chunking import chunk_text
from app.ingestion.parsers import extract_text
from app.models import Document


def index_document(db: Session, doc: Document, data: bytes) -> None:
    """Lit, découpe, vectorise et enregistre un document. Met à jour son statut."""
    try:
        chunks = chunk_text(extract_text(doc.kind, data))
        doc.chunks = store.add_chunks(doc.owner_id, doc.id, doc.filename, chunks)
        doc.status = "indexed" if doc.chunks else "failed"
    except Exception:
        doc.status = "failed"
        doc.chunks = 0
    db.commit()
