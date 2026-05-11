import logging
from typing import List

import numpy as np
from openai import OpenAI

from app.config import get_settings

logger = logging.getLogger(__name__)

_vector_size: int | None = None


def get_vector_size() -> int:
    global _vector_size
    if _vector_size is not None:
        return _vector_size
    # Проект работает в режиме OpenAI embeddings
    _vector_size = 1536
    return _vector_size


def embed_texts(texts: List[str], batch_size: int = 32) -> np.ndarray:
    if not texts:
        return np.zeros((0, get_vector_size()), dtype=np.float32)
    return _embed_openai(texts, batch_size=batch_size)


def _embed_openai(texts: List[str], batch_size: int) -> np.ndarray:
    s = get_settings()
    if not s.openai_api_key:
        raise ValueError("OPENAI_API_KEY не задана при EMBEDDING_MODE=openai")
    client = OpenAI(api_key=s.openai_api_key)
    all_vecs: list[np.ndarray] = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        r = client.embeddings.create(
            model=s.embedding_openai_model,
            input=batch,
        )
        for item in r.data:
            v = np.array(item.embedding, dtype=np.float32)
            n = np.linalg.norm(v)
            if n > 0:
                v = v / n
            all_vecs.append(v)
    if not all_vecs:
        return np.zeros((0, get_vector_size()), dtype=np.float32)
    return np.vstack(all_vecs)
