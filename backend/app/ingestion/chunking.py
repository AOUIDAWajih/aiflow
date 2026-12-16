def chunk_text(text: str, size: int = 160, overlap: int = 30) -> list[str]:
    """Découpe en fenêtres de `size` mots avec `overlap` mots de recouvrement."""
    if size <= overlap:
        raise ValueError("size doit être supérieur à overlap")
    words = text.split()
    if not words:
        return []
    step = size - overlap
    chunks = []
    for start in range(0, len(words), step):
        chunks.append(" ".join(words[start : start + size]))
        if start + size >= len(words):
            break
    return chunks
