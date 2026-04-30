import re
import statistics
from pathlib import Path

import pymupdf

from app.config import settings
from app.domain.document.models import DocumentKind

# Patterns that appear on ЭДО wrapper pages (Диадок, СБИС, etc.) but carry
# no contract content. Stripped before measuring meaningful text length.
_EDO_NOISE = re.compile(
    r"(передан через|диадок|сбис|контур|идентификатор документа"
    r"|страница \d+ из \d+|подпись соответствует|сертификат|доверенность"
    r"|gmt\+|gmt-|\b[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}\b)",
    re.IGNORECASE,
)


def _content_len(raw: str) -> int:
    """Return char count after stripping ЭДО noise and whitespace."""
    lines = [ln for ln in raw.splitlines() if not _EDO_NOISE.search(ln)]
    return len(" ".join(lines).strip())


def detect_kind(pdf_path: Path) -> DocumentKind:
    """Classify PDF as text or scan using three complementary heuristics.

    A document is considered TEXT only if ALL three conditions hold:
      1. Median content-chars per page  >= threshold
      2. Mean   content-chars per page  >= threshold
      3. At least half the pages individually exceed the threshold

    Any failure → SCAN (trigger OCR).  This intentionally errs on the side of
    OCR to avoid silently returning empty text for image-only pages.
    """
    threshold = settings.text_pdf_min_chars_per_page

    with pymupdf.open(pdf_path) as doc:
        if doc.page_count == 0:
            return DocumentKind.SCAN
        lengths = [_content_len(page.get_text("text") or "") for page in doc]

    if not any(lengths):
        return DocumentKind.SCAN

    median = statistics.median(lengths)
    mean = sum(lengths) / len(lengths)
    pages_above = sum(1 for n in lengths if n >= threshold)
    fraction_above = pages_above / len(lengths)

    is_text = (
        median >= threshold
        and mean >= threshold
        and fraction_above >= 0.5
    )
    return DocumentKind.TEXT if is_text else DocumentKind.SCAN
