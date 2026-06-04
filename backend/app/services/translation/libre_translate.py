"""LibreTranslate translator implementation."""

from typing import List

import httpx

from app.config import settings
from app.services.translation.base import AbstractTranslator


class LibreTranslateTranslator(AbstractTranslator):
    """Translator using a self-hosted LibreTranslate instance."""

    name = "libre_translate"

    def __init__(self, base_url: str = None):
        self.base_url = (base_url or settings.LIBRE_TRANSLATE_URL).rstrip("/")

    async def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        results = await self.translate_batch([text], source_lang, target_lang)
        return results[0] if results else text

    async def translate_batch(
        self, texts: List[str], source_lang: str, target_lang: str
    ) -> List[str]:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{self.base_url}/translate",
                json={
                    "q": texts,
                    "source": source_lang if source_lang != "auto" else "auto",
                    "target": target_lang,
                    "format": "text",
                },
            )
            resp.raise_for_status()
            data = resp.json()
            return data.get("translatedText", texts)

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{self.base_url}/languages")
                return resp.status_code == 200
        except Exception:
            return False
