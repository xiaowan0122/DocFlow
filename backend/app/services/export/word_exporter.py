"""Word (DOCX) exporter with layout preservation."""

from io import BytesIO
from typing import List

from app.services.document_parser import Segment


def export_to_docx(segments: List[Segment], title: str = "") -> bytes:
    """Convert a list of segments to a .docx file with formatting."""
    from docx import Document
    from docx.shared import Pt, Inches
    from docx.enum.text import WD_ALIGN_PARAGRAPH

    doc = Document()

    # Set default font
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(11)

    if title:
        h = doc.add_heading(title, level=0)
        h.alignment = WD_ALIGN_PARAGRAPH.CENTER

    for seg in segments:
        if seg.type == "heading":
            level = min(seg.level, 9) if seg.level else 1
            doc.add_heading(seg.text, level=level)
        elif seg.type == "paragraph":
            doc.add_paragraph(seg.text)
        elif seg.type == "list_item":
            meta = seg.metadata or {}
            items = meta.get("items", [seg.text])
            is_ordered = meta.get("ordered", False)
            for item in items:
                if is_ordered:
                    # python-docx doesn't natively support ordered lists well
                    doc.add_paragraph(item, style="List Number")
                else:
                    doc.add_paragraph(item, style="List Bullet")
        elif seg.type == "table":
            # Parse pipe-separated table text into a docx table
            rows = seg.text.strip().split("\n")
            if rows:
                num_cols = max(len(row.split("|")) for row in rows)
                table = doc.add_table(rows=len(rows), cols=num_cols, style="Table Grid")
                for r_idx, row_text in enumerate(rows):
                    cells = [c.strip() for c in row_text.split("|")]
                    for c_idx, cell_text in enumerate(cells):
                        if c_idx < num_cols:
                            table.cell(r_idx, c_idx).text = cell_text
        elif seg.type == "page_break":
            doc.add_page_break()

    buffer = BytesIO()
    doc.save(buffer)
    return buffer.getvalue()
