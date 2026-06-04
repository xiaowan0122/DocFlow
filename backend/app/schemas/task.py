"""Pydantic schemas for Task, Document, and TaskResult."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


# ── Enums as literals ──────────────────────────────────────────────

TaskType = str  # "translation" | "ocr" | "extraction"
TaskStatus = str  # "pending" | "queued" | "processing" | "completed" | "failed" | "cancelled"
ResultType = str  # "page" | "segment" | "heading" | "table" | "paragraph" | "list_item"


# ── Translation request ────────────────────────────────────────────

class TranslateTextRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=50000)
    source_lang: str = Field(default="auto", description="Source language code or 'auto'")
    target_lang: str = Field(..., min_length=2, max_length=10)
    output_format: str = Field(default="txt", description="txt | md | docx | pdf")


class LanguageDetectRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)


class LanguageDetectResponse(BaseModel):
    language: str
    confidence: float


# ── OCR request ────────────────────────────────────────────────────

class OcrBatchRequest(BaseModel):
    output_format: str = Field(default="docx", description="txt | md | docx | pdf")
    preserve_layout: bool = Field(default=True)
    source_language: str = Field(default="auto")


# ── Extraction request ─────────────────────────────────────────────

class ExtractUrlRequest(BaseModel):
    url: str = Field(..., min_length=1, max_length=2048)
    output_format: str = Field(default="markdown", description="txt | md | docx | pdf")


# ── Task response (common) ─────────────────────────────────────────

class TaskSummary(BaseModel):
    id: str
    task_type: str
    status: str
    progress: int
    progress_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None

    model_config = {"from_attributes": True}


class TaskStatusResponse(BaseModel):
    """Lightweight status for polling."""
    status: str
    progress: int
    progress_message: Optional[str] = None


class TaskDetail(BaseModel):
    id: str
    task_type: str
    status: str
    progress: int
    progress_message: Optional[str] = None
    input_params: dict
    output_metadata: Optional[dict] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    retry_count: int

    model_config = {"from_attributes": True}


class TaskCreateResponse(BaseModel):
    task_id: str
    status: str


class TaskListResponse(BaseModel):
    items: list[TaskSummary]
    total: int
    page: int
    page_size: int


# ── Document schemas ───────────────────────────────────────────────

class DocumentSummary(BaseModel):
    id: str
    original_name: str
    mime_type: str
    file_size_bytes: int
    file_extension: Optional[str] = None
    source_language: Optional[str] = None
    page_count: Optional[int] = None
    created_at: datetime

    model_config = {"from_attributes": True}


class DocumentListResponse(BaseModel):
    items: list[DocumentSummary]
    total: int


# ── Task Result schemas ────────────────────────────────────────────

class TaskResultSummary(BaseModel):
    id: str
    sequence_order: int
    result_type: str
    source_text: Optional[str] = None
    translated_text: Optional[str] = None
    confidence: Optional[float] = None

    model_config = {"from_attributes": True}


# ── Config schemas ─────────────────────────────────────────────────

class UserConfigResponse(BaseModel):
    google_translate_api_key: Optional[str] = None
    google_vision_api_key: Optional[str] = None
    deepl_api_key: Optional[str] = None
    preferred_translator: str
    preferred_ocr_engine: str

    model_config = {"from_attributes": True}


class UserConfigUpdate(BaseModel):
    google_translate_api_key: Optional[str] = None
    google_vision_api_key: Optional[str] = None
    deepl_api_key: Optional[str] = None
    preferred_translator: Optional[str] = None
    preferred_ocr_engine: Optional[str] = None


class SupportedLanguagesResponse(BaseModel):
    pairs: list[dict]
