"""Google Cloud Translation v3 translator (requires API key)."""

from typing import List

import httpx

from app.services.translation.base import AbstractTranslator


class GoogleTranslateTranslator(AbstractTranslator):
    """Translator using Google Cloud Translation API."""

    name = "google_translate"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://translation.googleapis.com/language/translate/v2"

    async def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        results = await self.translate_batch([text], source_lang, target_lang)
        return results[0] if results else text

    async def translate_batch(
        self, texts: List[str], source_lang: str, target_lang: str
    ) -> List[str]:
        # Google Translate API: max 128 texts per request
        chunk_size = 128
        all_results = []

        async with httpx.AsyncClient(timeout=30) as client:
            for i in range(0, len(texts), chunk_size):
                chunk = texts[i : i + chunk_size]
                params = {
                    "q": chunk,
                    "target": target_lang,
                    "format": "text",
                    "key": self.api_key,
                }
                if source_lang and source_lang != "auto":
                    params["source"] = source_lang

                resp = await client.post(self.base_url, json=params)
                resp.raise_for_status()
                data = resp.json()
                translations = data.get("data", {}).get("translations", [])
                all_results.extend(t.get("translatedText", "") for t in translations)

        return all_results

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.post(
                    f"{self.base_url}?key={self.api_key}",
                    json={"q": "test", "target": "en"},
                )
                return resp.status_code == 200
        except Exception:
            return False
