"""Celery tasks for document and text translation."""

import os
import tempfile
from datetime import datetime

from celery import Task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import selectinload

from app.config import settings
from app.tasks.celery_app import celery_app

# Create a synchronous engine wrapper for Celery tasks
# (Celery tasks run synchronously, so we use a sync approach with a DB session)
_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = create_async_engine(settings.DATABASE_URL, echo=False)
    return _engine


async def _update_task_status(task_id: str, **kwargs):
    """Update task fields in the database."""
    from app.models.task import Task

    engine = _get_engine()
    async with AsyncSession(engine) as session:
        task = await session.get(Task, task_id)
        if task:
            for key, value in kwargs.items():
                setattr(task, key, value)
            await session.commit()


async def _add_task_results(task_id: str, segments: list):
    """Store translation result segments in the database."""
    from app.models.task import TaskResult

    engine = _get_engine()
    async with AsyncSession(engine) as session:
        for idx, seg in enumerate(segments):
            result = TaskResult(
                task_id=task_id,
                sequence_order=idx,
                result_type=seg.get("type", "segment"),
                source_text=seg.get("source", ""),
                translated_text=seg.get("translated", ""),
                confidence=seg.get("confidence"),
            )
            session.add(result)
        await session.commit()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=60, name="translate_document")
def translate_document(self, task_id: str) -> dict:
    """
    Translate an uploaded document:
    1. Download from MinIO
    2. Parse into segments
    3. Translate each segment
    4. Export to requested format
    5. Upload result to MinIO
    """
    import asyncio
    return asyncio.get_event_loop().run_until_complete(
        _translate_document_async(task_id, self)
    )


async def _translate_document_async(task_id: str, celery_task: Task):
    from app.models.task import Task, Document
    from app.services.storage import get_storage
    from app.services.document_parser import parse_document, Segment
    from app.services.translation.dispatcher import TranslationDispatcher
    from app.services.export.markdown_exporter import export_to_markdown
    from app.services.export.word_exporter import export_to_docx
    from app.services.export.pdf_exporter import export_to_pdf
    from app.services.export.txt_exporter import export_to_txt

    engine = _get_engine()
    storage = get_storage()

    async with AsyncSession(engine) as session:
        task = await session.get(Task, task_id, options=[selectinload(Task.documents)])
        if not task:
            return {"error": "Task not found"}

        # Update status
        task.status = "processing"
        task.started_at = datetime.utcnow()
        await session.commit()

        try:
            input_params = task.input_params or {}
            source_lang = input_params.get("source_lang", "auto")
            target_lang = input_params.get("target_lang", "en")
            output_format = input_params.get("output_format", "docx")

            # Get the first document
            doc = task.documents[0] if task.documents else None
            if not doc:
                raise ValueError("No document attached to task")

            # Download from MinIO
            celery_task.update_state(
                state="PROGRESS", meta={"progress": 5, "message": "下载文档中..."}
            )
            await _update_task_status(task_id, progress=5, progress_message="下载文档中...")

            file_bytes = storage.download_bytes(settings.MINIO_BUCKET_DOCUMENTS, doc.stored_path)

            # Save to temp file for parsing
            suffix = f".{doc.file_extension}" if doc.file_extension else ""
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(file_bytes)
                tmp_path = tmp.name

            try:
                # Parse document
                celery_task.update_state(
                    state="PROGRESS", meta={"progress": 15, "message": "解析文档结构中..."}
                )
                await _update_task_status(task_id, progress=15, progress_message="解析文档结构中...")

                segments = parse_document(tmp_path, doc.file_extension or "")

                if not segments:
                    raise ValueError("No text content found in document")

                # Setup translator
                dispatcher = TranslationDispatcher(session, task.session_id)
                translator = await dispatcher.get_translator()

                # Translate segments
                total = len(segments)
                all_results = []

                for idx, seg in enumerate(segments):
                    progress = 15 + int(70 * (idx + 1) / total)
                    msg = f"翻译中 ({idx + 1}/{total})..."
                    celery_task.update_state(
                        state="PROGRESS", meta={"progress": progress, "message": msg}
                    )
                    await _update_task_status(task_id, progress=progress, progress_message=msg)

                    if seg.text.strip():
                        try:
                            translated = await translator.translate(
                                seg.text, source_lang, target_lang
                            )
                        except Exception:
                            translated = seg.text  # Keep original on failure
                    else:
                        translated = ""

                    all_results.append({
                        "type": seg.type,
                        "source": seg.text,
                        "translated": translated,
                        "confidence": None,
                        "metadata": seg.metadata,
                    })

                    # Build translated segment with original structure
                    seg.text = translated

                # Store results
                await _add_task_results(task_id, all_results)

                # Export
                celery_task.update_state(
                    state="PROGRESS", meta={"progress": 90, "message": "导出文件中..."}
                )
                await _update_task_status(task_id, progress=90, progress_message="导出文件中...")

                exporters = {
                    "docx": export_to_docx,
                    "pdf": export_to_pdf,
                    "md": export_to_markdown,
                    "txt": export_to_txt,
                }
                exporter = exporters.get(output_format, export_to_docx)
                result_bytes = exporter(segments)

                # Upload result
                result_key = f"{task.session_id}/{task_id}/result.{output_format}"
                storage.upload_bytes(
                    settings.MINIO_BUCKET_RESULTS,
                    result_key,
                    result_bytes,
                    f"application/{output_format}",
                )

                # Mark completed
                await _update_task_status(
                    task_id,
                    status="completed",
                    progress=100,
                    progress_message="翻译完成",
                    completed_at=datetime.utcnow(),
                    output_metadata={
                        "result_object_key": result_key,
                        "output_format": output_format,
                        "segment_count": len(segments),
                        "translator_used": translator.name,
                    },
                )

            finally:
                os.unlink(tmp_path)

            return {"task_id": task_id, "status": "completed"}

        except Exception as e:
            # Handle retry
            if task.retry_count < task.max_retries:
                await _update_task_status(
                    task_id,
                    retry_count=task.retry_count + 1,
                    error_message=str(e),
                )
                raise self.retry(exc=e)
            else:
                await _update_task_status(
                    task_id,
                    status="failed",
                    error_message=str(e),
                )
                return {"task_id": task_id, "status": "failed", "error": str(e)}


@celery_app.task(bind=True, max_retries=3, default_retry_delay=30, name="translate_text")
def translate_text(self, task_id: str, text: str, source_lang: str, target_lang: str) -> dict:
    """Translate plain text directly (lightweight, no file I/O)."""
    import asyncio
    return asyncio.get_event_loop().run_until_complete(
        _translate_text_async(task_id, text, source_lang, target_lang, self)
    )


async def _translate_text_async(
    task_id: str, text: str, source_lang: str, target_lang: str, celery_task: Task
):
    from app.models.task import Task
    from app.services.translation.dispatcher import TranslationDispatcher
    from app.services.export.txt_exporter import export_text
    from app.services.storage import get_storage

    engine = _get_engine()
    storage = get_storage()

    async with AsyncSession(engine) as session:
        task = await session.get(Task, task_id)
        if not task:
            return {"error": "Task not found"}

        task.status = "processing"
        task.started_at = datetime.utcnow()
        await session.commit()

        try:
            dispatcher = TranslationDispatcher(session, task.session_id)
            translator = await dispatcher.get_translator()

            celery_task.update_state(
                state="PROGRESS", meta={"progress": 30, "message": "翻译中..."}
            )
            await _update_task_status(task_id, progress=30, progress_message="翻译中...")

            translated = await translator.translate(text, source_lang, target_lang)

            # Store as a single result
            await _add_task_results(task_id, [{
                "type": "segment",
                "source": text,
                "translated": translated,
                "confidence": None,
            }])

            # Export
            result_bytes = export_text(translated)
            result_key = f"{task.session_id}/{task_id}/result.txt"
            storage.upload_bytes(
                settings.MINIO_BUCKET_RESULTS,
                result_key,
                result_bytes,
                "text/plain",
            )

            await _update_task_status(
                task_id,
                status="completed",
                progress=100,
                progress_message="翻译完成",
                completed_at=datetime.utcnow(),
                output_metadata={
                    "result_object_key": result_key,
                    "output_format": "txt",
                    "translator_used": translator.name,
                },
            )

            return {"task_id": task_id, "status": "completed", "translated_text": translated}

        except Exception as e:
            if task.retry_count < task.max_retries:
                await _update_task_status(task_id, retry_count=task.retry_count + 1, error_message=str(e))
                raise self.retry(exc=e)
            else:
                await _update_task_status(task_id, status="failed", error_message=str(e))
                return {"task_id": task_id, "status": "failed", "error": str(e)}
