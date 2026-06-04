"""OCR API endpoints."""

import uuid
from typing import Optional, List

from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.task import Task, Document
from app.schemas.task import (
    TaskCreateResponse,
    TaskDetail,
    TaskListResponse,
    TaskStatusResponse,
    TaskSummary,
)

router = APIRouter()


def _task_to_summary(task: Task) -> TaskSummary:
    return TaskSummary(
        id=task.id,
        task_type=task.task_type,
        status=task.status,
        progress=task.progress,
        progress_message=task.progress_message,
        created_at=task.created_at,
        completed_at=task.completed_at,
    )


@router.post("/batch", response_model=TaskCreateResponse)
async def ocr_batch(
    files: List[UploadFile] = File(...),
    output_format: str = Form(default="docx"),
    preserve_layout: bool = Form(default=True),
    source_language: str = Form(default="auto"),
    session_id: str = Form(default="default"),
    db: AsyncSession = Depends(get_db),
):
    """Upload multiple images or a ZIP/RAR archive for batch OCR."""
    from app.services.storage import get_storage
    from app.config import settings
    from app.tasks.ocr_task import ocr_batch as celery_ocr_batch
    import hashlib

    task_id = str(uuid.uuid4())

    task = Task(
        id=task_id,
        task_type="ocr",
        status="pending",
        session_id=session_id,
        input_params={
            "output_format": output_format,
            "preserve_layout": preserve_layout,
            "source_language": source_language,
            "file_count": len(files),
        },
    )
    db.add(task)

    storage = get_storage()
    doc_records = []

    for idx, file in enumerate(files):
        content = await file.read()
        file_size = len(content)
        checksum = hashlib.sha256(content).hexdigest()

        filename = file.filename or f"image_{idx}"
        ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

        mime_map = {
            "jpg": "image/jpeg", "jpeg": "image/jpeg", "png": "image/png",
            "zip": "application/zip", "rar": "application/x-rar-compressed",
        }
        mime_type = mime_map.get(ext, file.content_type or "application/octet-stream")

        doc_id = str(uuid.uuid4())
        object_key = f"{session_id}/{task_id}/{doc_id}.{ext}"
        storage.upload_bytes(settings.MINIO_BUCKET_DOCUMENTS, object_key, content, mime_type)

        doc = Document(
            id=doc_id,
            task_id=task_id,
            original_name=filename,
            stored_path=object_key,
            mime_type=mime_type,
            file_size_bytes=file_size,
            file_extension=ext,
            source_language=source_language if source_language != "auto" else None,
            checksum_sha256=checksum,
        )
        doc_records.append(doc)

    # Sort documents by original filename for sequential processing
    doc_records.sort(key=lambda d: d.original_name)
    for idx, doc in enumerate(doc_records):
        doc.metadata = doc.metadata or {}
        doc.metadata["sequence_order"] = idx

    db.add_all(doc_records)
    await db.commit()

    # Enqueue Celery task
    celery_result = celery_ocr_batch.delay(task_id)
    task.celery_task_id = celery_result.id
    task.status = "queued"
    await db.commit()

    return TaskCreateResponse(task_id=task_id, status="queued")


@router.get("/tasks", response_model=TaskListResponse)
async def list_ocr_tasks(
    session_id: str = Query(default="default"),
    status: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List OCR tasks for a session."""
    conditions = [Task.task_type == "ocr", Task.session_id == session_id]
    if status:
        conditions.append(Task.status == status)

    count_q = select(func.count(Task.id)).where(*conditions)
    total = (await db.execute(count_q)).scalar() or 0

    q = (
        select(Task)
        .where(*conditions)
        .order_by(Task.created_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )
    tasks = (await db.execute(q)).scalars().all()

    return TaskListResponse(
        items=[_task_to_summary(t) for t in tasks],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/tasks/{task_id}", response_model=TaskDetail)
async def get_ocr_task(task_id: str, db: AsyncSession = Depends(get_db)):
    """Get full detail of an OCR task."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskDetail.model_validate(task)


@router.get("/tasks/{task_id}/status", response_model=TaskStatusResponse)
async def get_ocr_task_status(task_id: str, db: AsyncSession = Depends(get_db)):
    """Lightweight polling for OCR task progress."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(
        status=task.status,
        progress=task.progress,
        progress_message=task.progress_message,
    )


@router.get("/tasks/{task_id}/download")
async def download_ocr_result(
    task_id: str,
    output_format: str = Query(default="docx"),
    db: AsyncSession = Depends(get_db),
):
    """Download the OCR result. Redirects to a presigned MinIO URL."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != "completed":
        raise HTTPException(status_code=400, detail="Task not yet completed")

    from app.services.storage import get_storage
    from app.config import settings
    from fastapi.responses import RedirectResponse

    storage = get_storage()
    object_key = f"{task.session_id}/{task_id}/result.{output_format}"
    url = storage.get_presigned_url(settings.MINIO_BUCKET_RESULTS, object_key)

    return RedirectResponse(url=url)
