import logging
from typing import List

import numpy as np
from fastapi import APIRouter, HTTPException
from qdrant_client import models

from app.schemas import SearchHit, SearchRequest, SearchResponse
from app.services.answering import build_short_answer
from app.services.embedder import embed_texts
from app.services.qdrant_service import get_client, search_vectors

router = APIRouter(prefix="/search", tags=["search"])
logger = logging.getLogger(__name__)
MIN_CONFIDENCE = 0.25


def _build_snippet(text: str, query: str, max_len: int = 260) -> str:
    t = " ".join((text or "").split())
    if len(t) <= max_len:
        return t
    q_words = [w.strip(".,!?;:()[]{}\"'").lower() for w in query.split() if len(w) > 2]
    idx = -1
    for w in q_words:
        pos = t.lower().find(w)
        if pos >= 0:
            idx = pos
            break
    if idx < 0:
        idx = 0
    start = max(0, idx - max_len // 3)
    end = min(len(t), start + max_len)
    snippet = t[start:end].strip()
    if start > 0:
        snippet = "..." + snippet
    if end < len(t):
        snippet = snippet + "..."
    return snippet


@router.post("", response_model=SearchResponse)
async def search(
    body: SearchRequest,
) -> SearchResponse:
    if not body.query.strip():
        raise HTTPException(400, "порожній запит")
    (vec,) = embed_texts([body.query.strip()], batch_size=1)
    if isinstance(vec, np.ndarray) and vec.ndim == 2 and vec.shape[0] == 1:
        vec = vec[0]
    c = get_client()
    did = str(body.document_id) if body.document_id else None
    hits: List[models.ScoredPoint] = search_vectors(
        c,
        np.asarray(vec, dtype=np.float32),
        limit=body.limit,
        document_id=did,
    )
    out: list[SearchHit] = []
    for h in hits:
        p = h.payload or {}
        text = p.get("text", "") or ""
        score = float(h.score) if h.score is not None else 0.0
        out.append(
            SearchHit(
                score=score,
                text=text,
                snippet=_build_snippet(text, body.query),
                document_id=str(p.get("document_id", "")),
                filename=str(p.get("filename", "")),
                chunk_index=int(p.get("chunk_index", 0)),
            )
        )
    answer: str | None = None
    grounded = False
    if out and out[0].score >= MIN_CONFIDENCE:
        try:
            answer, grounded = build_short_answer(
                body.query,
                [x.text for x in out[:3] if x.text],
            )
        except Exception as e:
            logger.warning("Short answer generation failed: %s", e)
    return SearchResponse(
        query=body.query,
        answer=answer,
        grounded=grounded,
        results=out,
        count=len(out),
    )
