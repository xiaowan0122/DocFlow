"""OCR dispatcher — selects the best available OCR engine."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.ocr.base import AbstractOcrEngine, OcrBlock
from app.services.ocr.paddle_ocr import PaddleOcrEngine
from app.services.ocr.google_vision import GoogleVisionOcrEngine


class OcrDispatcher:
    """
    Selects the appropriate OCR engine based on user configuration
    and service availability. Falls back gracefully.
    """

    def __init__(self, db: AsyncSession, session_id: str = "default"):
        self.db = db
        self.session_id = session_id
        self._engine: Optional[AbstractOcrEngine] = None

    async def get_engine(self) -> AbstractOcrEngine:
        """Resolve which OCR engine to use. Caches the result."""
        if self._engine is not None:
            return self._engine

        from app.models.task import UserConfig

        result = await self.db.execute(
            select(UserConfig).where(UserConfig.session_id == self.session_id)
        )
        config = result.scalar_one_or_none()

        preferred = config.preferred_ocr_engine if config else "paddleocr"

        # Try preferred engine first
        engine = await self._try_create(preferred, config)
        if engine:
            self._engine = engine
            return engine

        # Fallback to PaddleOCR
        engine = PaddleOcrEngine()
        if await engine.health_check():
            self._engine = engine
            return engine

        raise RuntimeError("No OCR service is available. Please check your configuration.")

    async def _try_create(self, name: str, config) -> Optional[AbstractOcrEngine]:
        """Try to create and health-check an OCR engine."""
        engine = None

        if name == "google_vision" and config and config.google_vision_api_key:
            engine = GoogleVisionOcrEngine(config.google_vision_api_key)
        elif name == "paddleocr":
            engine = PaddleOcrEngine()

        if engine and await engine.health_check():
            return engine
        return None
