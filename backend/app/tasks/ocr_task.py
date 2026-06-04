"""Celery tasks for OCR processing."""

import os
import tempfile
from datetime import datetime

from celery import Task
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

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


async def _add_ocr_result(task_id: str, seq: int, text: str, bbox: list, confidence: float, block_type: str):
    from app.models.task import TaskResult
    engine = get_engine()
    async with AsyncSession(engine) as session:
        result = TaskResult(
            task_id=task_id,
            sequence_order=seq,
            result_type=block_type,
            source_text=text,
            translated_text=None,
            bbox=bbox,
            confidence=confidence,
        )
        session.add(result)
        await session.commit()


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30, name="ocr_batch")
def ocr_batch(self, task_id: str) -> dict:
    """Batch OCR: process all documents attached to a task sequentially."""
    import asyncio
    return asyncio.get_event_loop().run_until_complete(_ocr_batch_async(task_id, self))


async def _ocr_batch_async(task_id: str, celery_task: Task):
    from app.models.task import Task, Document
    from app.services.storage import get_storage
    from app.services.ocr.dispatcher import OcrDispatcher
    from app.services.document_parser import Segment
    from app.services.export.markdown_exporter import export_to_markdown
    from app.services.export.word_exporter import export_to_docx
    from app.services.export.pdf_exporter import export_to_pdf
    from app.services.export.txt_exporter import export_to_txt

    engine = get_engine()
    storage = get_storage()

    async with AsyncSession(engine) as session:
        task = await session.get(Task, task_id, options=[selectinload(Task.documents)])
        if not task:
            return {"error": "Task not found"}

        task.status = "processing"
        task.started_at = datetime.utcnow()
        await session.commit()

        try:
            input_params = task.input_params or {}
            output_format = input_params.get("output_format", "docx")
            preserve_layout = input_params.get("preserve_layout", True)

            # Get OCR engine
            dispatcher = OcrDispatcher(session, task.session_id)
            engine_ocr = await dispatcher.get_engine()

            # Sort documents by original name for sequential processing
            docs = sorted(task.documents, key=lambda d: d.original_name)
            total = len(docs)

            all_segments = []
            seq_counter = 0

            for idx, doc in enumerate(docs):
                progress = 10 + int(75 * (idx + 1) / total)
                msg = f"OCR处理中 ({idx + 1}/{total}): {doc.original_name}"
                celery_task.update_state(
                    state="PROGRESS", meta={"progress": progress, "message": msg}
                )
                await _update_task_status(task_id, progress=progress, progress_message=msg)

                # Handle archives
                if doc.file_extension in ("zip", "rar"):
                    # Download and extract archive, then OCR each image
                    archive_bytes = storage.download_bytes(
                        settings.MINIO_BUCKET_DOCUMENTS, doc.stored_path
                    )
                    with tempfile.NamedTemporaryFile(delete=False, suffix=f".{doc.file_extension}") as tmp:
                        tmp.write(archive_bytes)
                        tmp_path = tmp.name

                    try:
                        from app.utils.archive import extract_archive
                        extract_dir = tempfile.mkdtemp()
                        image_files = extract_archive(tmp_path, extract_dir)

                        for img_path in image_files:
                            with open(img_path, "rb") as f:
                                img_bytes = f.read()
                            blocks = await engine_ocr.recognize(img_bytes)
                            for block in blocks:
                                seg = Segment(
                                    type=block.block_type if preserve_layout else "paragraph",
                                    text=block.text,
                                    bbox=block.bbox,
                                    metadata={"confidence": block.confidence, "source_file": os.path.basename(img_path)},
                                )
                                all_segments.append(seg)
                                seq_counter += 1
                                await _add_ocr_result(
                                    task_id, seq_counter, block.text, block.bbox, block.confidence, block.block_type
                                )
                    finally:
                        os.unlink(tmp_path)
                        import shutil
                        shutil.rmtree(extract_dir, ignore_errors=True)

                elif doc.file_extension in ("jpg", "jpeg", "png"):
                    # Direct image OCR
                    img_bytes = storage.download_bytes(
                        settings.MINIO_BUCKET_DOCUMENTS, doc.stored_path
                    )
                    blocks = await engine_ocr.recognize(img_bytes)

                    # Add page marker
                    all_segments.append(Segment(
                        type="heading",
                        text=f"[{doc.original_name}]",
                        level=2,
                    ))

                    for block in blocks:
                        seg = Segment(
                            type=block.block_type if preserve_layout else "paragraph",
                            text=block.text,
                            bbox=block.bbox,
                            metadata={"confidence": block.confidence, "source_file": doc.original_name},
                        )
                        all_segments.append(seg)
                        seq_counter += 1
                        await _add_ocr_result(
                            task_id, seq_counter, block.text, block.bbox, block.confidence, block.block_type
                        )
                else:
                    # Other formats: skip or try basic text extraction
                    pass

            # Export results
            await _update_task_status(task_id, progress=90, progress_message="导出文件中...")

            exporters = {
                "docx": export_to_docx,
                "pdf": export_to_pdf,
                "md": export_to_markdown,
                "txt": export_to_txt,
            }
            exporter = exporters.get(output_format, export_to_docx)
            result_bytes = exporter(all_segments, title="OCR Results")

            result_key = f"{task.session_id}/{task_id}/result.{output_format}"
            storage.upload_bytes(
                settings.MINIO_BUCKET_RESULTS, result_key, result_bytes,
                f"application/{output_format}",
            )

            await _update_task_status(
                task_id,
                status="completed",
                progress=100,
                progress_message="OCR完成",
                completed_at=datetime.utcnow(),
                output_metadata={
                    "result_object_key": result_key,
                    "output_format": output_format,
                    "total_pages": total,
                    "ocr_engine_used": engine_ocr.name,
                },
            )

            return {"task_id": task_id, "status": "completed"}

        except Exception as e:
            if task.retry_count < task.max_retries:
                await _update_task_status(task_id, retry_count=task.retry_count + 1, error_message=str(e))
                raise self.retry(exc=e)
            else:
                await _update_task_status(task_id, status="failed", error_message=str(e))
                return {"task_id": task_id, "status": "failed", "error": str(e)}


@celery_app.task(bind=True, max_retries=2, default_retry_delay=30, name="ocr_single")
def ocr_single(self, task_id: str, document_id: str) -> dict:
    """OCR a single document (used internally)."""
    import asyncio
    return asyncio.get_event_loop().run_until_complete(_ocr_single_async(task_id, document_id, self))


async def _ocr_single_async(task_id: str, document_id: str, celery_task: Task):
    # Simplified single-document OCR — delegates to batch logic
    # This is a lightweight wrapper; the real work is in ocr_batch
    return await _ocr_batch_async(task_id, celery_task)
