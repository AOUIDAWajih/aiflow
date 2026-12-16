from pathlib import Path

from fastapi import APIRouter, HTTPException, UploadFile
from sqlalchemy import select

from app.ai.rag import store
from app.api.deps import DB, CurrentUser
from app.core.config import settings
from app.models import Document
from app.schemas import DocumentOut
from app.services.indexing import index_document

router = APIRouter(prefix="/documents", tags=["documents"])
KINDS = {".pdf": "pdf", ".csv": "csv", ".docx": "docx", ".txt": "txt", ".md": "txt"}


def _own(db: DB, user: CurrentUser, doc_id: int) -> Document:
    d = db.get(Document, doc_id)
    if d is None or d.owner_id != user.id:
        raise HTTPException(404, "Document introuvable")
    return d


def stored_path(doc: Document) -> Path:
    return Path(settings.upload_dir) / f"{doc.id}.{doc.kind}"


@router.post("", response_model=DocumentOut, status_code=201)
async def upload(file: UploadFile, db: DB, user: CurrentUser) -> Document:
    name = file.filename or "document"
    kind = KINDS.get(Path(name).suffix.lower())
    if kind is None:
        raise HTTPException(415, "Formats acceptés : PDF, CSV, DOCX, TXT")
    content = await file.read()
    if len(content) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, "Fichier trop volumineux")
    doc = Document(owner_id=user.id, filename=name[:255], kind=kind)
    db.add(doc)
    db.commit()
    path = stored_path(doc)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    index_document(db, doc, content)
    return doc


@router.get("", response_model=list[DocumentOut])
def list_documents(db: DB, user: CurrentUser) -> list[Document]:
    q = select(Document).where(Document.owner_id == user.id).order_by(Document.id.desc())
    return list(db.scalars(q))


@router.get("/{doc_id}", response_model=DocumentOut)
def get(doc_id: int, db: DB, user: CurrentUser) -> Document:
    return _own(db, user, doc_id)


@router.post("/{doc_id}/reindex", response_model=DocumentOut)
def reindex(doc_id: int, db: DB, user: CurrentUser) -> Document:
    doc = _own(db, user, doc_id)
    path = stored_path(doc)
    if not path.exists():
        raise HTTPException(410, "Fichier source introuvable")
    store.delete_document(user.id, doc.id)
    index_document(db, doc, path.read_bytes())
    return doc


@router.delete("/{doc_id}", status_code=204)
def delete(doc_id: int, db: DB, user: CurrentUser) -> None:
    doc = _own(db, user, doc_id)
    store.delete_document(user.id, doc.id)
    stored_path(doc).unlink(missing_ok=True)
    db.delete(doc)
    db.commit()
