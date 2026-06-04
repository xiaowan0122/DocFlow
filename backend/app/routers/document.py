"""Document management API endpoints."""

from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.task import Document
from app.schemas.task import DocumentSummary, DocumentListResponse

router = APIRouter()


@router.get("", response_model=DocumentListResponse)
async def list_documents(
    session_id: str = Query(default="default"),
    task_id: Optional[str] = Query(default=None),
    db: AsyncSession = Depends(get_db),
):
    """List documents, optionally filtered by task."""
    conditions = []
    if task_id:
        conditions.append(Document.task_id == task_id)

    count_q = select(func.count(Document.id)).where(*conditions)
    total = (await db.execute(count_q)).scalar() or 0

    q = select(Document).where(*conditions).order_by(Document.created_at.desc()).limit(100)
    docs = (await db.execute(q)).scalars().all()

    return DocumentListResponse(
        items=[
            DocumentSummary(
                id=d.id,
                original_name=d.original_name,
                mime_type=d.mime_type,
                file_size_bytes=d.file_size_bytes,
                file_extension=d.file_extension,
                source_language=d.source_language,
                page_count=d.page_count,
                created_at=d.created_at,
            )
            for d in docs
        ],
        total=total,
    )


@router.get("/{document_id}")
async def download_document(document_id: str, db: AsyncSession = Depends(get_db)):
    """Download the original uploaded document via presigned URL."""
    doc = await db.get(Document, document_id)
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    from app.services.storage import get_storage
    from app.config import settings
    from fastapi.responses import RedirectResponse

    storage = get_storage()
    url = storage.get_presigned_url(settings.MINIO_BUCKET_DOCUMENTS, doc.stored_path)

    return RedirectResponse(url=url)
