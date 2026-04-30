from pathlib import Path

import pymupdf

from app.domain.document.models import Page


def extract_text_pages(pdf_path: Path) -> list[Page]:
    pages: list[Page] = []
    with pymupdf.open(pdf_path) as doc:
        for i, page in enumerate(doc, start=1):
            text = page.get_text("text") or ""
            pages.append(Page(number=i, text=text.strip()))
    return pages
