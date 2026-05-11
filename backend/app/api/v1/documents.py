import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import get_settings
from app.database import get_db
from app.models import Document, DocumentStatus
from app.schemas import DocumentCreateResponse, DocumentOut
from app.services.ingest import run_ingest_by_id
from app.services.qdrant_service import delete_by_document_id, get_client

router = APIRouter(prefix="/documents", tags=["documents"])
s = get_settings()
ALLOWED = {".txt", ".md", ".pdf", ".docx"}


@router.get("", response_model=list[DocumentOut])
async def list_documents(db: AsyncSession = Depends(get_db)) -> list[Document]:
    r = await db.execute(select(Document).order_by(Document.created_at.desc()))
    return list(r.scalars().all())


@router.get("/{doc_id}", response_model=DocumentOut)
async def get_one(doc_id: uuid.UUID, db: AsyncSession = Depends(get_db)) -> Document:
    d = await db.get(Document, doc_id)
    if not d:
        raise HTTPException(404, "Документ не знайдено")
    return d


@router.post("", response_model=DocumentCreateResponse)
async def upload(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
) -> DocumentCreateResponse:
    if not file.filename:
        raise HTTPException(400, "Без імені файла")
    suffix = Path(file.filename).suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(400, f"Дозволено: {', '.join(ALLOWED)}")
    max_b = s.max_file_mb * 1024 * 1024
    up_dir = Path(s.upload_dir)
    up_dir.mkdir(parents=True, exist_ok=True)
    new_id = uuid.uuid4()
    safe_name = f"{new_id}{suffix}"
    dest = up_dir / safe_name
    size = 0
    try:
        async with aiofiles.open(dest, "wb") as f:
            while True:
                chunk = await file.read(1024 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > max_b:
                    if dest.exists():
                        dest.unlink()
                    raise HTTPException(413, f"Файл більше {s.max_file_mb} МБ")
                await f.write(chunk)
    except HTTPException:
        raise
    except Exception as e:
        if dest.exists():
            dest.unlink()
        raise HTTPException(500, str(e)) from e

    doc = Document(
        id=new_id,
        filename=file.filename,
        storage_path=str(dest),
        status=DocumentStatus.pending.value,
    )
    db.add(doc)
    await db.commit()
    await db.refresh(doc)
    background.add_task(run_ingest_by_id, new_id)
    return DocumentCreateResponse(
        id=doc.id,
        filename=doc.filename,
        status=doc.status,
    )


@router.delete("/{doc_id}")
async def remove(
    doc_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
) -> dict:
    d = await db.get(Document, doc_id)
    if not d:
        raise HTTPException(404, "не знайдено")
    path = Path(d.storage_path)
    try:
        c = get_client()
        delete_by_document_id(c, str(doc_id))
    except Exception:
        pass
    await db.execute(delete(Document).where(Document.id == doc_id))
    await db.commit()
    if path.is_file():
        try:
            path.unlink()
        except OSError:
            pass
    return {"ok": True, "id": str(doc_id)}
