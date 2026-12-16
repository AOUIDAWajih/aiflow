import csv
import io

from docx import Document as DocxDocument
from pypdf import PdfReader


def extract_text(kind: str, data: bytes) -> str:
    """Extrait le texte brut d'un fichier PDF, DOCX, CSV ou TXT."""
    if kind == "pdf":
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((page.extract_text() or "") for page in reader.pages)
    if kind == "docx":
        doc = DocxDocument(io.BytesIO(data))
        parts = [p.text for p in doc.paragraphs if p.text.strip()]
        for table in doc.tables:
            for row in table.rows:
                parts.append(" | ".join(c.text.strip() for c in row.cells))
        return "\n".join(parts)
    text = data.decode("utf-8", errors="replace")
    if kind == "csv":
        rows = list(csv.DictReader(io.StringIO(text)))
        return "\n".join("; ".join(f"{k}: {v}" for k, v in r.items() if k) for r in rows)
    return text
