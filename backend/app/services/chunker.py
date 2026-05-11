def split_into_chunks(
    text: str,
    chunk_size: int = 500,
    overlap: int = 80,
) -> list[str]:
    if not text or not text.strip():
        return []
    text = " ".join(text.split())
    chunks: list[str] = []
    start = 0
    n = len(text)
    while start < n:
        end = min(start + chunk_size, n)
        part = text[start:end].strip()
        if part:
            chunks.append(part)
        if end >= n:
            break
        start = end - overlap
        if start < 0:
            start = 0
    return chunks
