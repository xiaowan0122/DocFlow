"""DeepL translator (requires API key)."""

from typing import List

import httpx

from app.services.translation.base import AbstractTranslator


class DeepLTranslator(AbstractTranslator):
    """Translator using DeepL API."""

    name = "deepl"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://api-free.deepl.com/v2"

    async def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        results = await self.translate_batch([text], source_lang, target_lang)
        return results[0] if results else text

    async def translate_batch(
        self, texts: List[str], source_lang: str, target_lang: str
    ) -> List[str]:
        # DeepL: max 50 texts per request
        chunk_size = 50
        all_results = []

        # DeepL uses uppercase language codes
        lang_map = {
            "zh": "ZH",
            "en": "EN-US",
            "ko": "KO",
            "ja": "JA",
        }
        dl_target = lang_map.get(target_lang, target_lang.upper())
        dl_source = lang_map.get(source_lang, source_lang.upper()) if source_lang != "auto" else None

        async with httpx.AsyncClient(timeout=30) as client:
            for i in range(0, len(texts), chunk_size):
                chunk = texts[i : i + chunk_size]
                payload = {
                    "text": chunk,
                    "target_lang": dl_target,
                }
                if dl_source:
                    payload["source_lang"] = dl_source

                resp = await client.post(
                    f"{self.base_url}/translate",
                    json=payload,
                    headers={
                        "Authorization": f"DeepL-Auth-Key {self.api_key}",
                        "Content-Type": "application/json",
                    },
                )
                resp.raise_for_status()
                data = resp.json()
                translations = data.get("translations", [])
                all_results.extend(t.get("text", "") for t in translations)

        return all_results

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.post(
                    f"{self.base_url}/usage",
                    headers={"Authorization": f"DeepL-Auth-Key {self.api_key}"},
                )
                return resp.status_code == 200
        except Exception:
            return False
