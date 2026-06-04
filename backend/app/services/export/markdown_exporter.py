"""Markdown exporter — converts segments/OCR results to Markdown."""

from typing import List
from app.services.document_parser import Segment


def export_to_markdown(segments: List[Segment], title: str = "") -> bytes:
    """Convert a list of segments to Markdown-formatted bytes."""
    lines = []

    if title:
        lines.append(f"# {title}")
        lines.append("")

    for seg in segments:
        if seg.type == "heading":
            prefix = "#" * min(seg.level, 6)
            lines.append(f"{prefix} {seg.text}")
            lines.append("")
        elif seg.type == "paragraph":
            lines.append(seg.text)
            lines.append("")
        elif seg.type == "list_item":
            meta = seg.metadata or {}
            items = meta.get("items", [seg.text])
            is_ordered = meta.get("ordered", False)
            for idx, item in enumerate(items):
                if is_ordered:
                    lines.append(f"{idx + 1}. {item}")
                else:
                    lines.append(f"- {item}")
            lines.append("")
        elif seg.type == "table":
            lines.append(seg.text)
            lines.append("")
        elif seg.type == "page_break":
            lines.append("---")
            lines.append("")

    content = "\n".join(lines)
    return content.encode("utf-8")
