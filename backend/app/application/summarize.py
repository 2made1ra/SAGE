from app.domain.document.models import ExtractedDocument
from app.infrastructure.llm.client import LMStudioClient
from app.infrastructure.llm.prompts import (
    SUMMARIZE_PAGE_SYSTEM,
    SUMMARIZE_REDUCE_SYSTEM,
    summarize_page_prompt,
    summarize_reduce_prompt,
)
from app.logging import get_logger

log = get_logger(__name__)


async def summarize_document(doc: ExtractedDocument, llm: LMStudioClient) -> str:
    """Map-reduce summary: per-page summaries → single combined summary.

    For very short documents (1 page) we still go through the per-page step,
    then reduce trivially.
    """
    if not doc.pages:
        return ""

    page_summaries: list[str] = []
    for p in doc.pages:
        if not p.text.strip():
            continue
        try:
            s = await llm.chat(
                SUMMARIZE_PAGE_SYSTEM,
                summarize_page_prompt(p.number, p.text),
                temperature=0.2,
            )
            page_summaries.append(s.strip())
        except Exception as e:
            log.warning("page %s summary failed: %s", p.number, e)

    if not page_summaries:
        return ""
    if len(page_summaries) == 1:
        return page_summaries[0]

    try:
        return (
            await llm.chat(
                SUMMARIZE_REDUCE_SYSTEM,
                summarize_reduce_prompt(page_summaries),
                temperature=0.2,
            )
        ).strip()
    except Exception as e:
        log.warning("reduce summary failed: %s; returning concatenation", e)
        return " ".join(page_summaries)
