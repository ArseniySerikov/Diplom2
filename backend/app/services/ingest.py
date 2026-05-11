import logging
import uuid
from pathlib import Path

import numpy as np
from sqlalchemy import update
from app.database import SessionLocal
from app.models import Document, DocumentStatus
from app.services.chunker import split_into_chunks
from app.services.embedder import embed_texts
from app.services.parser import parse_file
from app.services.qdrant_service import delete_by_document_id, get_client, upsert_chunks

logger = logging.getLogger(__name__)
BATCH = 32


async def run_ingest_by_id(document_id: uuid.UUID) -> None:
    """Фон: парсинг → чанки → векторы → Qdrant, обновление PostgreSQL."""
    async with SessionLocal() as session:  # type: ignore[call-arg]
        r = await session.get(Document, document_id)
        if not r:
            return
        await session.execute(
            update(Document)
            .where(Document.id == document_id)
            .values(status=DocumentStatus.processing.value, error_message=None)
        )
        await session.commit()

    async with SessionLocal() as session2:  # type: ignore[call-arg]
        r = await session2.get(Document, document_id)
        if not r:
            return
        path = Path(r.storage_path)
        try:
            text = parse_file(path)
            char_count = len(text)
            chunks = split_into_chunks(
                text,
                chunk_size=500,
                overlap=80,
            )
            if not chunks:
                r.char_count = char_count
                r.status = DocumentStatus.failed.value
                r.error_message = "Порожній або нечитабельний документ"
                r.chunk_count = 0
                await session2.commit()
                return
            q = get_client()
            delete_by_document_id(q, str(document_id))
            total = 0
            for i in range(0, len(chunks), BATCH):
                part = chunks[i : i + BATCH]
                vecs: np.ndarray = embed_texts(part, batch_size=BATCH)
                n = upsert_chunks(
                    q,
                    str(document_id),
                    r.filename,
                    part,
                    vecs,
                    start_index=i,
                )
                total += n
            r.char_count = char_count
            r.status = DocumentStatus.completed.value
            r.chunk_count = total
            r.error_message = None
            await session2.commit()
        except Exception as e:
            logger.exception("ingest %s: %s", document_id, e)
            r = await session2.get(Document, document_id)
            if r:
                r.status = DocumentStatus.failed.value
                r.error_message = str(e)[:4000]
                await session2.commit()
