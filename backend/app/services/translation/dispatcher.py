"""Translation dispatcher — selects the best available translator."""

from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.translation.base import AbstractTranslator
from app.services.translation.libre_translate import LibreTranslateTranslator
from app.services.translation.google_translate import GoogleTranslateTranslator
from app.services.translation.deepl import DeepLTranslator


class TranslationDispatcher:
    """
    Selects the appropriate translator based on user configuration
    and service availability. Falls back gracefully.
    """

    def __init__(self, db: AsyncSession, session_id: str = "default"):
        self.db = db
        self.session_id = session_id
        self._translator: Optional[AbstractTranslator] = None

    async def get_translator(self) -> AbstractTranslator:
        """Resolve which translator to use. Caches the result."""
        if self._translator is not None:
            return self._translator

        from app.models.task import UserConfig

        result = await self.db.execute(
            select(UserConfig).where(UserConfig.session_id == self.session_id)
        )
        config = result.scalar_one_or_none()

        preferred = config.preferred_translator if config else "libre_translate"

        # Try preferred translator first
        translator = await self._try_create(preferred, config)
        if translator:
            self._translator = translator
            return translator

        # Fallback to LibreTranslate
        translator = LibreTranslateTranslator()
        if await translator.health_check():
            self._translator = translator
            return translator

        raise RuntimeError("No translation service is available. Please check your configuration.")

    async def _try_create(self, name: str, config) -> Optional[AbstractTranslator]:
        """Try to create and health-check a translator."""
        translator = None

        if name == "google_translate" and config and config.google_translate_api_key:
            translator = GoogleTranslateTranslator(config.google_translate_api_key)
        elif name == "deepl" and config and config.deepl_api_key:
            translator = DeepLTranslator(config.deepl_api_key)
        elif name == "libre_translate":
            translator = LibreTranslateTranslator()

        if translator and await translator.health_check():
            return translator
        return None
