"""PaddleOCR HTTP wrapper service for DocFlow."""

import io
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File
from paddleocr import PaddleOCR


ocr: PaddleOCR = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global ocr
    ocr = PaddleOCR(use_angle_cls=True, lang="ch", use_gpu=False)
    yield


app = FastAPI(title="PaddleOCR Service", lifespan=lifespan)


@app.get("/health")
async def health():
    return {"status": "ok", "engine": "paddleocr"}


@app.post("/ocr")
async def ocr_endpoint(file: UploadFile = File(...)):
    """Run OCR on an uploaded image."""
    image_bytes = await file.read()
    image = io.BytesIO(image_bytes)

    results = ocr.ocr(image)

    blocks = []
    if results and results[0]:
        for line in results[0]:
            bbox = line[0]
            text = line[1][0]
            confidence = line[1][1]

            # Calculate bounding box
            if bbox and len(bbox) >= 4:
                x0 = min(p[0] for p in bbox)
                y0 = min(p[1] for p in bbox)
                x1 = max(p[0] for p in bbox)
                y1 = max(p[1] for p in bbox)
            else:
                x0 = y0 = x1 = y1 = 0

            # Heuristic: short text → title, otherwise text
            block_type = "title" if len(text) < 30 and confidence > 0.8 else "text"

            blocks.append({
                "text": text,
                "bbox": [x0, y0, x1, y1],
                "confidence": confidence,
                "type": block_type,
            })

    return {"results": blocks}
