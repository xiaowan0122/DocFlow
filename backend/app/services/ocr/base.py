"""Abstract base class for OCR engines."""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class OcrBlock:
    """A single detected text block from OCR."""

    text: str
    bbox: List[float]  # [x0, y0, x1, y1]
    confidence: float
    block_type: str = "text"  # "text" | "title" | "table" | "figure"


class AbstractOcrEngine(ABC):
    """Interface that all OCR engines must implement."""

    name: str = "base"

    @abstractmethod
    async def recognize(self, image_bytes: bytes) -> List[OcrBlock]:
        """Run OCR on a single image and return detected text blocks."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the OCR service is available."""
        ...
