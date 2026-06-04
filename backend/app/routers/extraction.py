"""Web content extraction API endpoints."""

import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.task import Task
from app.schemas.task import (
    ExtractUrlRequest,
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


@router.post("/url", response_model=TaskCreateResponse)
async def extract_url(
    body: ExtractUrlRequest,
    session_id: str = Query(default="default"),
    db: AsyncSession = Depends(get_db),
):
    """Submit a URL for content extraction. Returns a task ID for polling."""
    from app.tasks.extraction_task import extract_web_content

    task_id = str(uuid.uuid4())

    task = Task(
        id=task_id,
        task_type="extraction",
        status="pending",
        session_id=session_id,
        input_params={
            "url": body.url,
            "output_format": body.output_format,
        },
    )
    db.add(task)
    await db.commit()

    celery_result = extract_web_content.delay(task_id, body.url, body.output_format)
    task.celery_task_id = celery_result.id
    task.status = "queued"
    await db.commit()

    return TaskCreateResponse(task_id=task_id, status="queued")


@router.get("/tasks", response_model=TaskListResponse)
async def list_extraction_tasks(
    session_id: str = Query(default="default"),
    status: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """List extraction tasks for a session."""
    conditions = [Task.task_type == "extraction", Task.session_id == session_id]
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
async def get_extraction_task(task_id: str, db: AsyncSession = Depends(get_db)):
    """Get full detail of an extraction task."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskDetail.model_validate(task)


@router.get("/tasks/{task_id}/status", response_model=TaskStatusResponse)
async def get_extraction_task_status(task_id: str, db: AsyncSession = Depends(get_db)):
    """Lightweight polling for extraction task progress."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(
        status=task.status,
        progress=task.progress,
        progress_message=task.progress_message,
    )


@router.get("/tasks/{task_id}/download")
async def download_extraction_result(
    task_id: str,
    output_format: str = Query(default="markdown"),
    db: AsyncSession = Depends(get_db),
):
    """Download the extracted content. Redirects to a presigned MinIO URL."""
    task = await db.get(Task, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status != "completed":
        raise HTTPException(status_code=400, detail="Task not yet completed")

    from app.services.storage import get_storage
    from app.config import settings

    storage = get_storage()
    object_key = f"{task.session_id}/{task_id}/result.{output_format}"
    url = storage.get_presigned_url(settings.MINIO_BUCKET_RESULTS, object_key)

    return RedirectResponse(url=url)
