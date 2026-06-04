"""File type detection and validation utilities."""

import os
from typing import Optional

# Maps file extensions to MIME types and categories
EXTENSION_MAP = {
    # Text / Markup
    "txt": ("text/plain", "text"),
    "md": ("text/markdown", "text"),
    # PDF
    "pdf": ("application/pdf", "pdf"),
    # Word
    "docx": ("application/vnd.openxmlformats-officedocument.wordprocessingml.document", "docx"),
    "doc": ("application/msword", "docx"),
    # Images
    "jpg": ("image/jpeg", "image"),
    "jpeg": ("image/jpeg", "image"),
    "png": ("image/png", "image"),
    # Archives
    "zip": ("application/zip", "archive"),
    "rar": ("application/x-rar-compressed", "archive"),
}

# Maximum upload size in bytes
MAX_UPLOAD_SIZE = 100 * 1024 * 1024  # 100 MB

# Categories that are directly translatable (text-based)
TRANSLATABLE_CATEGORIES = {"text", "pdf", "docx"}

# Categories that need OCR first
OCR_CATEGORIES = {"image"}


def get_file_info(filename: str) -> dict:
    """Get MIME type and category from filename extension."""
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    mime_type, category = EXTENSION_MAP.get(ext, ("application/octet-stream", "unknown"))
    return {
        "extension": ext,
        "mime_type": mime_type,
        "category": category,
    }


def is_translatable(filename: str) -> bool:
    """Check if a file can be directly translated (has extractable text)."""
    info = get_file_info(filename)
    return info["category"] in TRANSLATABLE_CATEGORIES


def is_ocr_candidate(filename: str) -> bool:
    """Check if a file needs OCR processing."""
    info = get_file_info(filename)
    return info["category"] in OCR_CATEGORIES


def is_archive(filename: str) -> bool:
    """Check if a file is a compressed archive."""
    info = get_file_info(filename)
    return info["category"] == "archive"


def validate_file_size(size: int) -> bool:
    """Check if file size is within limits."""
    return 0 < size <= MAX_UPLOAD_SIZE


def validate_file_type(filename: str, allowed_categories: Optional[set] = None) -> bool:
    """Check if file type is supported."""
    info = get_file_info(filename)
    if info["category"] == "unknown":
        return False
    if allowed_categories is not None:
        return info["category"] in allowed_categories
    return True
