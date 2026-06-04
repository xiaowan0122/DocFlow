"""Abstract base class for translation engines."""

from abc import ABC, abstractmethod
from typing import List


class AbstractTranslator(ABC):
    """Interface that all translation engines must implement."""

    name: str = "base"

    @abstractmethod
    async def translate(self, text: str, source_lang: str, target_lang: str) -> str:
        """Translate a single text string."""
        ...

    @abstractmethod
    async def translate_batch(
        self, texts: List[str], source_lang: str, target_lang: str
    ) -> List[str]:
        """Translate multiple text strings (batch-optimized)."""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the translation service is available."""
        ...

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass
