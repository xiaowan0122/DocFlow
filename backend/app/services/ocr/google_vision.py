"""Google Cloud Vision OCR engine (requires API key)."""

import base64
from typing import List

import httpx

from app.services.ocr.base import AbstractOcrEngine, OcrBlock


class GoogleVisionOcrEngine(AbstractOcrEngine):
    """OCR using Google Cloud Vision API."""

    name = "google_vision"

    def __init__(self, api_key: str):
        self.api_key = api_key
        self.base_url = "https://vision.googleapis.com/v1/images:annotate"

    async def recognize(self, image_bytes: bytes) -> List[OcrBlock]:
        encoded = base64.b64encode(image_bytes).decode("utf-8")

        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"{self.base_url}?key={self.api_key}",
                json={
                    "requests": [{
                        "image": {"content": encoded},
                        "features": [{"type": "DOCUMENT_TEXT_DETECTION"}],
                    }]
                },
            )
            resp.raise_for_status()
            data = resp.json()

        blocks = []
        response = data.get("responses", [{}])[0]
        annotation = response.get("fullTextAnnotation", {})

        for page in annotation.get("pages", []):
            for block in page.get("blocks", []):
                for para in block.get("paragraphs", []):
                    words = []
                    bbox = None
                    confidence_sum = 0
                    word_count = 0

                    for word in para.get("words", []):
                        word_text = "".join(
                            s.get("text", "") for s in word.get("symbols", [])
                        )
                        words.append(word_text)
                        word_count += 1
                        if word.get("confidence"):
                            confidence_sum += word["confidence"]

                        # Use first word's bounding box as para bbox
                        if bbox is None and word.get("boundingBox"):
                            vb = word["boundingBox"]["vertices"]
                            if len(vb) >= 4:
                                bbox = [
                                    vb[0].get("x", 0), vb[0].get("y", 0),
                                    vb[2].get("x", 0), vb[2].get("y", 0),
                                ]

                    text = " ".join(words)
                    confidence = confidence_sum / word_count if word_count > 0 else 0.0

                    # Heuristic block type detection
                    block_type = "text"
                    if word_count <= 5 and len(text) < 80:
                        block_type = "title"

                    blocks.append(OcrBlock(
                        text=text,
                        bbox=bbox or [0, 0, 0, 0],
                        confidence=confidence,
                        block_type=block_type,
                    ))

        return blocks

    async def health_check(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(
                    f"https://vision.googleapis.com/v1/operations?key={self.api_key}"
                )
                return resp.status_code in (200, 403)  # 403=valid key, no permission
        except Exception:
            return False
