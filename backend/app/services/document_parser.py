"""Document parsing pipeline — dispatches to format-specific parsers."""

import os
from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Segment:
    """A unit of extracted text with formatting metadata."""

    type: str  # "heading" | "paragraph" | "table" | "list_item" | "image" | "page_break"
    text: str
    level: int = 0  # For headings: 1=h1, 2=h2, etc.
    metadata: dict = field(default_factory=dict)
    children: List["Segment"] = field(default_factory=list)
    bbox: Optional[list] = None  # [x0, y0, x1, y1] in points


def parse_document(file_path: str, file_extension: str) -> List[Segment]:
    """
    Parse a document file into a list of Segment objects.
    Dispatches to the appropriate parser based on file extension.
    """
    ext = file_extension.lower().lstrip(".")

    parsers = {
        "txt": _parse_txt,
        "md": _parse_md,
        "docx": _parse_docx,
        "pdf": _parse_pdf,
    }

    parser = parsers.get(ext)
    if not parser:
        raise ValueError(f"Unsupported file format for parsing: .{ext}")

    return parser(file_path)


# ── TXT Parser ─────────────────────────────────────────────────────

def _parse_txt(file_path: str) -> List[Segment]:
    """Parse a plain text file into paragraph segments."""
    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        text = f.read()

    segments = []
    for para in text.split("\n\n"):
        para = para.strip()
        if not para:
            continue
        # Simple heuristic: short all-caps lines are headings
        if len(para) < 120 and para.isupper():
            segments.append(Segment(type="heading", text=para, level=1))
        else:
            segments.append(Segment(type="paragraph", text=para))

    return segments


# ── Markdown Parser ─────────────────────────────────────────────────

def _parse_md(file_path: str) -> List[Segment]:
    """Parse a Markdown file, detecting headings, lists, and paragraphs."""
    import re

    with open(file_path, "r", encoding="utf-8", errors="replace") as f:
        lines = f.readlines()

    segments = []
    i = 0

    while i < len(lines):
        line = lines[i].rstrip()

        # Heading
        heading_match = re.match(r"^(#{1,6})\s+(.+)", line)
        if heading_match:
            level = len(heading_match.group(1))
            segments.append(Segment(
                type="heading",
                text=heading_match.group(2).strip(),
                level=level,
            ))
            i += 1
            continue

        # Unordered list
        list_match = re.match(r"^[\-\*\+]\s+(.+)", line)
        if list_match:
            list_items = [list_match.group(1).strip()]
            i += 1
            while i < len(lines) and re.match(r"^[\-\*\+]\s+(.+)", lines[i]):
                list_items.append(re.match(r"^[\-\*\+]\s+(.+)", lines[i]).group(1).strip())
                i += 1
            segments.append(Segment(
                type="list_item",
                text="\n".join(list_items),
                metadata={"items": list_items},
            ))
            continue

        # Ordered list
        ol_match = re.match(r"^\d+\.\s+(.+)", line)
        if ol_match:
            list_items = [ol_match.group(1).strip()]
            i += 1
            while i < len(lines) and re.match(r"^\d+\.\s+(.+)", lines[i]):
                list_items.append(re.match(r"^\d+\.\s+(.+)", lines[i]).group(1).strip())
                i += 1
            segments.append(Segment(
                type="list_item",
                text="\n".join(list_items),
                metadata={"items": list_items, "ordered": True},
            ))
            continue

        # Blank line
        if not line.strip():
            i += 1
            continue

        # Paragraph — accumulate consecutive non-empty lines
        para_lines = [line]
        i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r"^(#{1,6}\s|[\-\*\+]\s|\d+\.\s)", lines[i]):
            para_lines.append(lines[i].rstrip())
            i += 1
        segments.append(Segment(type="paragraph", text=" ".join(para_lines)))

    return segments


# ── DOCX Parser ─────────────────────────────────────────────────────

def _parse_docx(file_path: str) -> List[Segment]:
    """Parse a Word document using python-docx."""
    from docx import Document as DocxDocument

    doc = DocxDocument(file_path)
    segments = []

    for para in doc.paragraphs:
        text = para.text.strip()
        if not text:
            continue

        style_name = para.style.name.lower() if para.style else ""

        # Heuristic: detect heading by style name
        if "heading" in style_name or "title" in style_name:
            level = 1
            for digit in "123456789":
                if digit in style_name:
                    level = int(digit)
                    break
            segments.append(Segment(type="heading", text=text, level=level))
        elif "list" in style_name:
            segments.append(Segment(
                type="list_item",
                text=text,
                metadata={"style": para.style.name},
            ))
        else:
            segments.append(Segment(type="paragraph", text=text))

    # Extract tables
    for table in doc.tables:
        table_rows = []
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells]
            table_rows.append(cells)

        # Format as pipe-separated for structured output
        table_text = "\n".join(" | ".join(row) for row in table_rows)
        segments.append(Segment(
            type="table",
            text=table_text,
            metadata={"rows": table_rows},
        ))

    return segments


# ── PDF Parser ──────────────────────────────────────────────────────

def _parse_pdf(file_path: str) -> List[Segment]:
    """Parse a PDF document using PyMuPDF (fitz)."""
    import fitz  # PyMuPDF

    doc = fitz.open(file_path)
    segments = []

    for page_num in range(len(doc)):
        page = doc[page_num]
        blocks = page.get_text("dict")["blocks"]

        for block in blocks:
            if block["type"] == 0:  # Text block
                block_text = ""
                font_sizes = []
                for line in block["lines"]:
                    for span in line["spans"]:
                        block_text += span["text"]
                        font_sizes.append(span["size"])
                    block_text += "\n"

                block_text = block_text.strip()
                if not block_text:
                    continue

                avg_font_size = sum(font_sizes) / len(font_sizes) if font_sizes else 12
                bbox = block["bbox"]

                # Heuristic: large font → heading
                if avg_font_size > 16 and len(block_text) < 200:
                    segments.append(Segment(
                        type="heading",
                        text=block_text,
                        level=1 if avg_font_size > 20 else 2,
                        bbox=list(bbox),
                    ))
                else:
                    segments.append(Segment(
                        type="paragraph",
                        text=block_text,
                        bbox=list(bbox),
                        metadata={"font_size": avg_font_size},
                    ))

            elif block["type"] == 1:  # Image block
                segments.append(Segment(
                    type="image",
                    text="",
                    bbox=list(block["bbox"]),
                    metadata={"image_info": "embedded_image"},
                ))

    doc.close()
    return segments
