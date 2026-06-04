"""Core domain models: Task, Document, TaskResult, UserConfig."""

import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    String,
    Integer,
    Float,
    Text,
    DateTime,
    ForeignKey,
    BigInteger,
    CheckConstraint,
    Index,
    JSON,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.models.base import Base


def gen_uuid() -> str:
    return str(uuid.uuid4())


class Task(Base):
    """Polymorphic task table for translation, OCR, and extraction tasks."""

    __tablename__ = "tasks"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    task_type = Column(
        String(20),
        nullable=False,
    )
    status = Column(
        String(20),
        nullable=False,
        default="pending",
    )
    progress = Column(Integer, nullable=False, default=0)
    progress_message = Column(String(500), nullable=True)

    input_params = Column(JSON, nullable=False, default=dict)
    output_metadata = Column(JSON, nullable=True)

    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    celery_task_id = Column(String(255), nullable=True)

    session_id = Column(String(64), nullable=False, default="default")

    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, nullable=False, default=0)
    max_retries = Column(Integer, nullable=False, default=3)

    documents = relationship("Document", back_populates="task", cascade="all, delete-orphan")
    results = relationship("TaskResult", back_populates="task", cascade="all, delete-orphan")

    __table_args__ = (
        CheckConstraint(
            "task_type IN ('translation', 'ocr', 'extraction')",
            name="ck_task_type",
        ),
        CheckConstraint(
            "status IN ('pending', 'queued', 'processing', 'completed', 'failed', 'cancelled')",
            name="ck_task_status",
        ),
        CheckConstraint("progress BETWEEN 0 AND 100", name="ck_progress_range"),
        Index("ix_tasks_session_status", "session_id", "status"),
        Index("ix_tasks_created_at", "created_at"),
    )


class Document(Base):
    """Uploaded file metadata, linked to a task."""

    __tablename__ = "documents"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    task_id = Column(UUID(as_uuid=False), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    original_name = Column(String(500), nullable=False)
    stored_path = Column(String(1000), nullable=False)
    mime_type = Column(String(100), nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    file_extension = Column(String(20), nullable=True)
    source_language = Column(String(10), nullable=True)
    page_count = Column(Integer, nullable=True)
    checksum_sha256 = Column(String(64), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    task = relationship("Task", back_populates="documents")

    __table_args__ = (Index("ix_documents_task", "task_id"),)


class TaskResult(Base):
    """Per-segment or per-page result for a task."""

    __tablename__ = "task_results"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    task_id = Column(UUID(as_uuid=False), ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False)
    sequence_order = Column(Integer, nullable=False, default=0)
    result_type = Column(
        String(20),
        nullable=False,
    )
    source_text = Column(Text, nullable=True)
    translated_text = Column(Text, nullable=True)
    bbox = Column(JSON, nullable=True)
    confidence = Column(Float, nullable=True)
    metadata = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    task = relationship("Task", back_populates="results")

    __table_args__ = (
        CheckConstraint(
            "result_type IN ('page', 'segment', 'heading', 'table', 'paragraph', 'list_item')",
            name="ck_result_type",
        ),
        Index("ix_task_results_task", "task_id", "sequence_order"),
    )


class UserConfig(Base):
    """Per-user (per-session) configuration for API keys and preferences."""

    __tablename__ = "user_config"

    id = Column(UUID(as_uuid=False), primary_key=True, default=gen_uuid)
    session_id = Column(String(64), nullable=False, unique=True)
    google_translate_api_key = Column(String(255), nullable=True)
    google_vision_api_key = Column(String(255), nullable=True)
    deepl_api_key = Column(String(255), nullable=True)
    preferred_translator = Column(String(50), nullable=False, default="libre_translate")
    preferred_ocr_engine = Column(String(50), nullable=False, default="paddleocr")
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)
