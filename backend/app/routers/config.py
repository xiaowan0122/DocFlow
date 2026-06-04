"""User configuration API endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.task import UserConfig
from app.schemas.task import (
    UserConfigResponse,
    UserConfigUpdate,
    SupportedLanguagesResponse,
)

router = APIRouter()

# Supported language pairs
SUPPORTED_LANGUAGES = [
    {"source": "zh", "target": "en", "label": "中文 → English"},
    {"source": "en", "target": "zh", "label": "English → 中文"},
    {"source": "zh", "target": "ko", "label": "中文 → 한국어"},
    {"source": "ko", "target": "zh", "label": "한국어 → 中文"},
    {"source": "en", "target": "ko", "label": "English → 한국어"},
    {"source": "ko", "target": "en", "label": "한국어 → English"},
    {"source": "zh", "target": "ja", "label": "中文 → 日本語"},
    {"source": "ja", "target": "zh", "label": "日本語 → 中文"},
    {"source": "en", "target": "ja", "label": "English → 日本語"},
    {"source": "ja", "target": "en", "label": "日本語 → English"},
    {"source": "auto", "target": "en", "label": "自动检测 → English"},
    {"source": "auto", "target": "zh", "label": "自动检测 → 中文"},
    {"source": "auto", "target": "ko", "label": "自动检测 → 한국어"},
    {"source": "auto", "target": "ja", "label": "自动检测 → 日本語"},
]


async def _get_or_create_config(session_id: str, db: AsyncSession) -> UserConfig:
    result = await db.execute(
        select(UserConfig).where(UserConfig.session_id == session_id)
    )
    config = result.scalar_one_or_none()
    if not config:
        config = UserConfig(session_id=session_id)
        db.add(config)
        await db.commit()
        await db.refresh(config)
    return config


@router.get("", response_model=UserConfigResponse)
async def get_config(
    session_id: str = "default",
    db: AsyncSession = Depends(get_db),
):
    """Get user configuration (API keys are masked)."""
    config = await _get_or_create_config(session_id, db)
    return UserConfigResponse(
        google_translate_api_key=_mask_key(config.google_translate_api_key),
        google_vision_api_key=_mask_key(config.google_vision_api_key),
        deepl_api_key=_mask_key(config.deepl_api_key),
        preferred_translator=config.preferred_translator,
        preferred_ocr_engine=config.preferred_ocr_engine,
    )


@router.put("", response_model=UserConfigResponse)
async def update_config(
    body: UserConfigUpdate,
    session_id: str = "default",
    db: AsyncSession = Depends(get_db),
):
    """Update user configuration."""
    config = await _get_or_create_config(session_id, db)

    if body.google_translate_api_key is not None:
        config.google_translate_api_key = body.google_translate_api_key
    if body.google_vision_api_key is not None:
        config.google_vision_api_key = body.google_vision_api_key
    if body.deepl_api_key is not None:
        config.deepl_api_key = body.deepl_api_key
    if body.preferred_translator is not None:
        config.preferred_translator = body.preferred_translator
    if body.preferred_ocr_engine is not None:
        config.preferred_ocr_engine = body.preferred_ocr_engine

    await db.commit()
    await db.refresh(config)

    return UserConfigResponse(
        google_translate_api_key=_mask_key(config.google_translate_api_key),
        google_vision_api_key=_mask_key(config.google_vision_api_key),
        deepl_api_key=_mask_key(config.deepl_api_key),
        preferred_translator=config.preferred_translator,
        preferred_ocr_engine=config.preferred_ocr_engine,
    )


@router.get("/languages", response_model=SupportedLanguagesResponse)
async def get_supported_languages():
    """Return the list of supported language pairs."""
    return SupportedLanguagesResponse(pairs=SUPPORTED_LANGUAGES)


def _mask_key(key: str | None) -> str | None:
    """Mask an API key for safe display."""
    if not key:
        return None
    if len(key) <= 8:
        return "*" * len(key)
    return key[:4] + "*" * (len(key) - 8) + key[-4:]
