import io
from pathlib import Path

import pymupdf
import pytesseract
from PIL import Image

from app.config import settings
from app.domain.document.models import Page


def ocr_pages(pdf_path: Path) -> list[Page]:
    """Render each page with PyMuPDF and run Tesseract OCR (lang=settings.tesseract_lang)."""
    pages: list[Page] = []
    zoom = settings.ocr_dpi / 72.0
    matrix = pymupdf.Matrix(zoom, zoom)
    with pymupdf.open(pdf_path) as doc:
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            text = pytesseract.image_to_string(img, lang=settings.tesseract_lang)
            pages.append(Page(number=i, text=(text or "").strip()))
    return pages
