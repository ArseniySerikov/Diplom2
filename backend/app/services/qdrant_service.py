import logging
import uuid
from typing import List

import numpy as np
from qdrant_client import QdrantClient, models

from app.config import get_settings
from app.services.embedder import get_vector_size

logger = logging.getLogger(__name__)


def get_client() -> QdrantClient:
    s = get_settings()
    return QdrantClient(url=s.qdrant_url)


def ensure_collection(client: QdrantClient) -> None:
    s = get_settings()
    name = s.qdrant_collection
    size = get_vector_size()
    exists = False
    try:
        c = client.get_collection(name)
        exists = True
        try:
            ex_size = c.config.params.vectors.size  # type: ignore[attr-defined]
            if ex_size != size:
                logger.warning(
                    "Размер коллекции %s (%s) не совпадает с текущей моделью (%s). "
                    "Удалите коллекцию в Qdrant или смените EMBEDDING_MODE/модель.",
                    name,
                    ex_size,
                    size,
                )
        except Exception:
            # несовпадения структуры ответа Qdrant не должны ронять запуск API
            logger.debug("Cannot read collection vector size for %s", name)
    except Exception:
        exists = False
    if not exists:
        logger.info("Creating Qdrant collection: %s dim=%s", name, size)
        client.create_collection(
            collection_name=name,
            vectors_config=models.VectorParams(
                size=size,
                distance=models.Distance.COSINE,
            ),
        )
    # индекс по document_id для фильтра и удаления
    try:
        client.create_payload_index(
            collection_name=name,
            field_name="document_id",
            field_schema="keyword",
        )
    except Exception as e:  # уже существует
        logger.debug("Payload index document_id: %s", e)


def upsert_chunks(
    client: QdrantClient,
    document_id: str,
    source_filename: str,
    chunk_texts: List[str],
    vectors: np.ndarray,
    start_index: int = 0,
) -> int:
    if len(chunk_texts) != len(vectors):
        raise ValueError("Число чанков и векторов не совпадает")
    s = get_settings()
    name = s.qdrant_collection
    points: list[models.PointStruct] = []
    for j, (txt, vec) in enumerate(zip(chunk_texts, vectors, strict=True)):
        pid = str(uuid.uuid4())
        points.append(
            models.PointStruct(
                id=pid,
                vector=vec.tolist() if isinstance(vec, np.ndarray) else vec,
                payload={
                    "document_id": document_id,
                    "chunk_index": start_index + j,
                    "text": txt[:20000],  # лимит payload
                    "filename": source_filename,
                },
            )
        )
    if not points:
        return 0
    client.upsert(collection_name=name, points=points, wait=True)
    return len(points)


def search_vectors(
    client: QdrantClient,
    query_vector: np.ndarray,
    limit: int = 10,
    document_id: str | None = None,
) -> list[models.ScoredPoint]:
    s = get_settings()
    name = s.qdrant_collection
    v = query_vector.tolist() if isinstance(query_vector, np.ndarray) else list(query_vector)
    flt: models.Filter | None = None
    if document_id is not None:
        flt = models.Filter(
            must=[
                models.FieldCondition(
                    key="document_id",
                    match=models.MatchValue(value=document_id),
                )
            ]
        )
    hits = client.search(
        collection_name=name,
        query_vector=v,
        limit=limit,
        with_payload=True,
        query_filter=flt,
    )
    return list(hits)


def delete_by_document_id(client: QdrantClient, document_id: str) -> None:
    s = get_settings()
    name = s.qdrant_collection
    flt = models.Filter(
        must=[
            models.FieldCondition(
                key="document_id",
                match=models.MatchValue(value=str(document_id)),
            )
        ]
    )
    try:
        client.delete(
            collection_name=name,
            points_selector=flt,
        )
    except TypeError:
        # деякі версії qdrant-client: параметр `filter=`
        client.delete(collection_name=name, filter=flt)  # type: ignore[call-arg]
