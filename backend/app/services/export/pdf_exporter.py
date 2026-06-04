"""PDF exporter using weasyprint (Markdown → HTML → PDF)."""

from typing import List
from app.services.document_parser import Segment
from app.services.export.markdown_exporter import export_to_markdown


def export_to_pdf(segments: List[Segment], title: str = "") -> bytes:
    """Convert segments to a PDF via Markdown → HTML → PDF pipeline."""
    import markdown
    from weasyprint import HTML

    md_content = export_to_markdown(segments, title).decode("utf-8")

    # Convert Markdown to HTML with styling
    html_body = markdown.markdown(md_content, extensions=["tables", "fenced_code"])

    html_doc = f"""<!DOCTYPE html>
<html lang="zh">
<head>
<meta charset="utf-8">
<style>
  body {{
    font-family: 'Segoe UI', 'Noto Sans SC', sans-serif;
    font-size: 12pt;
    line-height: 1.6;
    max-width: 800px;
    margin: 40px auto;
    padding: 20px;
    color: #333;
  }}
  h1 {{ font-size: 24pt; border-bottom: 2px solid #1a73e8; padding-bottom: 8px; }}
  h2 {{ font-size: 18pt; }}
  h3 {{ font-size: 14pt; }}
  table {{ border-collapse: collapse; width: 100%; margin: 12px 0; }}
  th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
  th {{ background-color: #f2f2f2; }}
  ul, ol {{ margin: 8px 0; padding-left: 24px; }}
  hr {{ border: none; border-top: 1px solid #eee; margin: 24px 0; }}
</style>
</head>
<body>
{html_body}
</body>
</html>"""

    return HTML(string=html_doc).write_pdf()
