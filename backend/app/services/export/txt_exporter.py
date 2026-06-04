"""Plain text exporter."""

from typing import List
from app.services.document_parser import Segment


def export_to_txt(segments: List[Segment], title: str = "") -> bytes:
    """Convert a list of segments to plain text."""
    lines = []

    if title:
        lines.append(title)
        lines.append("=" * len(title))
        lines.append("")

    for seg in segments:
        if seg.type == "heading":
            if seg.level == 1:
                lines.append(seg.text.upper())
                lines.append("")
            else:
                lines.append(seg.text)
                lines.append("")
        elif seg.type == "paragraph":
            lines.append(seg.text)
            lines.append("")
        elif seg.type == "list_item":
            meta = seg.metadata or {}
            items = meta.get("items", [seg.text])
            for idx, item in enumerate(items):
                if meta.get("ordered"):
                    lines.append(f"  {idx + 1}. {item}")
                else:
                    lines.append(f"  • {item}")
            lines.append("")
        elif seg.type == "table":
            lines.append(seg.text)
            lines.append("")
        elif seg.type == "page_break":
            lines.append("-" * 40)
            lines.append("")

    content = "\n".join(lines)
    return content.encode("utf-8")


def export_text(text: str, title: str = "") -> bytes:
    """Direct text export, preserving the original text."""
    lines = []
    if title:
        lines.append(title)
        lines.append("=" * len(title))
        lines.append("")
    lines.append(text)
    return "\n".join(lines).encode("utf-8")
