"""Web content extraction using trafilatura for boilerplate removal."""

import re
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ExtractedContent:
    """Structured content extracted from a web page."""

    title: str
    url: str
    markdown: str
    plain_text: str
    metadata: dict = field(default_factory=dict)


async def extract_from_url(url: str) -> ExtractedContent:
    """
    Fetch a URL and extract the main content, stripping ads, nav, etc.
    Uses trafilatura for intelligent boilerplate removal.
    """
    import trafilatura
    import httpx

    async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
        resp = await client.get(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            },
        )
        resp.raise_for_status()
        html = resp.text
        final_url = str(resp.url)

    # trafilatura extraction
    downloaded = trafilatura.extract(
        html,
        url=final_url,
        output_format="markdown",
        include_links=True,
        include_images=False,
        include_formatting=True,
        favor_precision=True,
    )

    title = _extract_title(html)

    if not downloaded:
        # Fallback: basic HTML-to-text
        from html.parser import HTMLParser

        class TextExtractor(HTMLParser):
            def __init__(self):
                super().__init__()
                self.texts = []
                self.skip_tags = {"script", "style", "nav", "footer", "header", "aside"}

            def handle_data(self, data):
                self.texts.append(data)

        extractor = TextExtractor()
        extractor.feed(html)
        plain = " ".join(t.strip() for t in extractor.texts if t.strip())
        return ExtractedContent(
            title=title or "Untitled",
            url=final_url,
            markdown=plain,
            plain_text=plain,
        )

    # Plain text version
    plain_text = trafilatura.extract(
        html,
        url=final_url,
        output_format="text",
        include_links=False,
        include_images=False,
        include_formatting=False,
    )

    return ExtractedContent(
        title=title or "Untitled",
        url=final_url,
        markdown=downloaded,
        plain_text=plain_text or downloaded,
    )


def _extract_title(html: str) -> Optional[str]:
    """Extract the page title from HTML."""
    match = re.search(r"<title[^>]*>(.*?)</title>", html, re.IGNORECASE | re.DOTALL)
    if match:
        return match.group(1).strip()
    return None
