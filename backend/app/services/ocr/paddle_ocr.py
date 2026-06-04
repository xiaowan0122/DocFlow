"""PaddleOCR engine — communicates with a PaddleOCR HTTP service."""

from typing import List

import httpx

from app.config import settings
from app.services.ocr.base import AbstractOcrEngine, OcrBlock


class PaddleOcrEngine(AbstractOcrEngine):
    """OCR using a self-hosted PaddleOCR service via HTTP API."""

    name = "paddleocr"

    def __init__(self, base_url: str = None):
        self.base_url = (base_url or settings.PADDLEOCR_URL).rstrip("/")

    async def recognize(self, image_bytes: bytes) -> List[OcrBlock]:
        async with httpx.AsyncClient(timeout=120) as client:
            resp = await client.post(
                f"{self.base_url}/ocr",
                files={"file": ("image.png", image_bytes, "image/png")},
            )
            resp.raise_for_status()
            data = resp.json()

        blocks = []
        for item in data.get("results", []):
            blocks.append(OcrBlock(
                text=item.get("text", ""),
                bbox=item.get("bbox", [0, 0, 0, 0]),
                confidence=item.get("confidence", 0.0),
                block_type=item.get("type", "text"),
            ))

        return blocks

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{self.base_url}/health")
                return resp.status_code == 200
        except Exception:
            return False
