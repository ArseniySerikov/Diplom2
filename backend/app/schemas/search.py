import uuid
from typing import List, Optional

from pydantic import BaseModel, Field


class SearchRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=4000)
    limit: int = Field(10, ge=1, le=50)
    document_id: Optional[uuid.UUID] = None


class SearchHit(BaseModel):
    score: float
    text: str
    snippet: str
    document_id: str
    filename: str
    chunk_index: int


class SearchResponse(BaseModel):
    query: str
    answer: str | None = None
    grounded: bool = False
    results: List[SearchHit]
    count: int
