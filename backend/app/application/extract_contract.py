from pathlib import Path

from pydantic import ValidationError

from app.application.summarize import summarize_document
from app.config import settings
from app.domain.contract.models import ContractFields, ExtractionResult, merge_fields
from app.domain.document.models import DocumentKind, ExtractedDocument, Page
from app.infrastructure.conversion.libreoffice import convert_to_pdf
from app.infrastructure.llm.client import LLMError, LMStudioClient
from app.infrastructure.llm.prompts import (
    EXTRACT_SYSTEM,
    extract_retry_prompt,
    extract_user_prompt,
)
from app.infrastructure.pdf.detector import detect_kind
from app.infrastructure.pdf.ocr import ocr_pages
from app.infrastructure.pdf.text_extractor import extract_text_pages
from app.logging import get_logger

log = get_logger(__name__)


PDF_SUFFIXES = {".pdf"}
OFFICE_SUFFIXES = {".doc", ".docx", ".rtf", ".odt"}


async def ensure_pdf(src: Path, work_dir: Path) -> Path:
    suffix = src.suffix.lower()
    if suffix in PDF_SUFFIXES:
        return src
    if suffix in OFFICE_SUFFIXES:
        return await convert_to_pdf(src, work_dir)
    raise ValueError(f"Unsupported file type: {suffix}")


def chunk_pages(pages: list[Page], chunk_size: int) -> list[list[Page]]:
    if chunk_size <= 0:
        return [pages]
    return [pages[i : i + chunk_size] for i in range(0, len(pages), chunk_size)]


def _pages_to_text(pages: list[Page]) -> str:
    return "\n\n".join(f"[стр. {p.number}]\n{p.text}" for p in pages if p.text.strip())


async def _extract_one(text: str, llm: LMStudioClient) -> tuple[ContractFields, bool]:
    """Single LLM extraction with one validation retry. Returns (fields, partial)."""
    try:
        raw = await llm.chat_json(EXTRACT_SYSTEM, extract_user_prompt(text))
        return ContractFields.model_validate(raw), False
    except (ValidationError, LLMError) as e:
        log.warning("first extract attempt failed: %s; retrying", e)
        try:
            raw = await llm.chat_json(EXTRACT_SYSTEM, extract_retry_prompt(text, str(e)))
            return ContractFields.model_validate(raw), False
        except (ValidationError, LLMError) as e2:
            log.error("retry extract failed: %s", e2)
            return ContractFields(), True


async def extract_contract(src: Path, work_dir: Path, llm: LMStudioClient) -> ExtractionResult:
    pdf_path = await ensure_pdf(src, work_dir)
    kind = detect_kind(pdf_path)
    log.info("doc kind: %s", kind)

    pages = ocr_pages(pdf_path) if kind == DocumentKind.SCAN else extract_text_pages(pdf_path)
    doc = ExtractedDocument(kind=kind, pages=pages)

    chunks = chunk_pages(doc.pages, settings.llm_page_chunk_size)
    fields = ContractFields()
    partial = False
    for chunk in chunks:
        chunk_text = _pages_to_text(chunk)
        if not chunk_text.strip():
            continue
        chunk_fields, p = await _extract_one(chunk_text, llm)
        partial = partial or p
        fields = merge_fields(fields, chunk_fields)

    summary = await summarize_document(doc, llm)

    return ExtractionResult(
        fields=fields,
        summary=summary,
        partial=partial,
        source_pages=doc.total_pages,
        document_kind=kind.value,
    )
