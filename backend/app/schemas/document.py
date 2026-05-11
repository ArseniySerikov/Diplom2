import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DocumentOut(BaseModel):
    id: uuid.UUID
    filename: str
    status: str
    char_count: int
    chunk_count: int
    error_message: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentCreateResponse(BaseModel):
    id: uuid.UUID
    filename: str
    status: str
    message: str = "Завантаження прийнято, індексація в фоні"
