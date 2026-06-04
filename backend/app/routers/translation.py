"""Translation API endpoints."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, UploadFile, File, Form, Query, HTTPException
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.task import Task, Document, TaskResult
from app.schemas.task import (
    TranslateTextRequest,
    LanguageDetectRequest,
    LanguageDetectResponse,
    TaskCreateResponse,
    TaskDetail,
    TaskListResponse,
    TaskStatusResponse,
    TaskSummary,
    TaskResultSummary,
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


@router.post("/document", response_model=TaskCreateResponse)
async def translate_document(
    file: UploadFile = File(...),
    source_lang: str = Form(default="auto"),
    target_lang: str = Form(default="en"),
    output_format: str = Form(default="docx"),
    session_id: str = Form(default="default"),
    db: AsyncSession = Depends(get_db),
):
    """Upload a document for translation. Returns a task ID for polling."""
    from app.services.storage import get_storage
    from app.tasks.translation_task import translate_document as celery_translate_doc
    import hashlib

    # Read file content
    content = await file.read()
    file_size = len(content)
    checksum = hashlib.sha256(content).hexdigest()

    # Determine file extension and mime type
    filename = file.filename or "untitled"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

    # Map mime types
    mime_map = {
        "txt": "text/plain",
        "md": "text/markdown",
        "pdf": "application/pdf",
        "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "doc": "application/msword",
        "jpg": "image/jpeg",
        "jpeg": "image/jpeg",
        "png": "image/png",
    }
    mime_type = mime_map.get(ext, file.content_type or "application/octet-stream")

    # Create task
    task_id = str(uuid.uuid4())
    doc_id = str(uuid.uuid4())

    task = Task(
        id=task_id,
        task_type="translation",
        status="pending",
        session_id=session_id,
        input_params={
            "source_lang": source_lang,
            "target_lang": target_lang,
            "output_format": output_format,
            "original_filename": filename,
        },
    )
    db.add(task)

    # Upload to MinIO
    storage = get_storage()
    object_key = f"{session_id}/{task_id}/{doc_id}.{ext}"
    storage.upload_bytes(settings.BUCKET_DOCUMENTS, object_key, content, mime_type)

    # Create document record
    doc = Document(
        id=doc_id,
        task_id=task_id,
        original_name=filename,
        stored_path=object_key,
        mime_type=mime_type,
        file_size_bytes=file_size,
        file_extension=ext,
        source_language=source_lang if source_lang != "auto" else None,
        checksum_sha256=checksum,
    )
    db.add(doc)
    await db.commit()

    # Enqueue Celery task
    celery_result = celery_translate_doc.delay(task_id)
    task.celery_task_id = celery_result.id
    task.status = "queued"
    await db.commit()

    return TaskCreateResponse(task_id=task_id, status="queued")


@router.post("/text", response_model=TaskCreateResponse)
async def translate_text(
    body: TranslateTextRequest,
    session_id: str = Query(default="default"),
    db: AsyncSession = Depends(get_db),
):
    """Translate raw text. Returns a task ID for polling."""
    from app.tasks.translation_task import translate_text as celery_translate_text

    task_id = str(uuid.uuid4())

    task = Task(
        id=task_id,
        task_type="translation",
        status="pending",
        session_id=session_id,
        input_params={
            "text": body.text,
            "source_lang": body.source_lang,
            "target_lang": body.target_lang,
            "output_format": body.output_format,
        },
    )
    db.add(task)
    await db.commit()

    celery_result = celery_translate_text.delay(task_id, body.text, body.source_lang, body.target_lang)
    task.celery_task_id = celery_result.id
    task.status = "queued"
    await db.commit()

    return TaskCreateResponse(task_id=task_id, status="queued")


@router.get("/tasks", response_model=TaskListResponse)
async def list_translation_tasks(
    session_id: str = Query(default="default"),
    status: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List translation tasks for a session."""
    conditions = [Task.task_type == "translation", Task.session_id == session_id]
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
async def get_translation_task(task_id: str, db: AsyncSession = Depends(get_db)):
    """Get full detail of a translation task including results."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskDetail.model_validate(task)


@router.get("/tasks/{task_id}/status", response_model=TaskStatusResponse)
async def get_task_status(task_id: str, db: AsyncSession = Depends(get_db)):
    """Lightweight endpoint for polling task progress."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(
        status=task.status,
        progress=task.progress,
        progress_message=task.progress_message,
    )


@router.get("/tasks/{task_id}/download")
async def download_translation_result(
    task_id: str,
    output_format: str = Query(default="docx"),
    db: AsyncSession = Depends(get_db),
):
    """Download the translated document. Redirects to a presigned MinIO URL."""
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


@router.post("/detect-language", response_model=LanguageDetectResponse)
async def detect_language(body: LanguageDetectRequest):
    """Detect the language of input text."""
    from app.utils.language_utils import detect_language as do_detect
    lang, confidence = do_detect(body.text)
    return LanguageDetectResponse(language=lang, confidence=confidence)


# Needed at module level
from app.config import settings
