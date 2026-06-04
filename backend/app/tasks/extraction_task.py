"""Celery tasks for web content extraction."""

from datetime import datetime

from celery import Task
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.tasks.celery_app import celery_app
from app.tasks.translation_task import _get_engine as get_engine


async def _update_task_status(task_id: str, **kwargs):
    from app.models.task import Task
    engine = get_engine()
    async with AsyncSession(engine) as session:
        task = await session.get(Task, task_id)
        if task:
            for key, value in kwargs.items():
                setattr(task, key, value)
            await session.commit()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60, name="extract_web_content")
def extract_web_content(self, task_id: str, url: str, output_format: str = "markdown") -> dict:
    """Extract content from a web URL."""
    import asyncio
    return asyncio.get_event_loop().run_until_complete(
        _extract_web_content_async(task_id, url, output_format, self)
    )


async def _extract_web_content_async(
    task_id: str, url: str, output_format: str, celery_task: Task
):
    from app.models.task import Task
    from app.services.extraction.web_extractor import extract_from_url
    from app.services.storage import get_storage
    from app.services.export.markdown_exporter import export_to_markdown
    from app.services.export.word_exporter import export_to_docx
    from app.services.export.pdf_exporter import export_to_pdf
    from app.services.export.txt_exporter import export_to_txt
    from app.services.document_parser import Segment

    engine = get_engine()
    storage = get_storage()

    async with AsyncSession(engine) as session:
        task = await session.get(Task, task_id)
        if not task:
            return {"error": "Task not found"}

        task.status = "processing"
        task.started_at = datetime.utcnow()
        await session.commit()

        try:
            celery_task.update_state(
                state="PROGRESS", meta={"progress": 10, "message": "正在获取网页内容..."}
            )
            await _update_task_status(task_id, progress=10, progress_message="正在获取网页内容...")

            # Extract content
            extracted = await extract_from_url(url)

            celery_task.update_state(
                state="PROGRESS", meta={"progress": 50, "message": "正在解析网页结构..."}
            )
            await _update_task_status(task_id, progress=50, progress_message="正在解析网页结构...")

            # Convert extracted markdown to segments for export
            segments = [Segment(type="paragraph", text=extracted.markdown)]

            # Export to requested format
            exporters = {
                "markdown": lambda segs, title: export_to_markdown(segs, title),
                "md": lambda segs, title: export_to_markdown(segs, title),
                "docx": export_to_docx,
                "pdf": export_to_pdf,
                "txt": export_to_txt,
            }
            exporter = exporters.get(output_format, exporters["markdown"])
            result_bytes = exporter(segments, extracted.title)

            # Upload result
            ext = "md" if output_format == "markdown" else output_format
            result_key = f"{task.session_id}/{task_id}/result.{ext}"
            content_type_map = {
                "markdown": "text/markdown",
                "md": "text/markdown",
                "docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                "pdf": "application/pdf",
                "txt": "text/plain",
            }
            content_type = content_type_map.get(output_format, "text/markdown")

            storage.upload_bytes(
                settings.MINIO_BUCKET_RESULTS, result_key, result_bytes, content_type
            )

            await _update_task_status(
                task_id,
                status="completed",
                progress=100,
                progress_message="提取完成",
                completed_at=datetime.utcnow(),
                output_metadata={
                    "result_object_key": result_key,
                    "output_format": output_format,
                    "source_url": url,
                    "page_title": extracted.title,
                },
            )

            return {
                "task_id": task_id,
                "status": "completed",
                "title": extracted.title,
                "url": extracted.url,
            }

        except Exception as e:
            if task.retry_count < task.max_retries:
                await _update_task_status(task_id, retry_count=task.retry_count + 1, error_message=str(e))
                raise self.retry(exc=e)
            else:
                await _update_task_status(task_id, status="failed", error_message=str(e))
                return {"task_id": task_id, "status": "failed", "error": str(e)}
