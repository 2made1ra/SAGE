import uuid
from pathlib import Path

import aiofiles
from fastapi import APIRouter, File, HTTPException, UploadFile

from app.api.v1.schemas import (
    ContractListItem,
    SaveRequest,
    SaveResponse,
    UploadResponse,
)
from app.application.extract_contract import OFFICE_SUFFIXES, PDF_SUFFIXES, extract_contract
from app.config import settings
from app.infrastructure.llm.client import LMStudioClient
from app.infrastructure.persistence.repositories import ContractRepository
from app.logging import get_logger

router = APIRouter(prefix="/documents", tags=["documents"])
log = get_logger(__name__)

ALLOWED = PDF_SUFFIXES | OFFICE_SUFFIXES


@router.post("/upload", response_model=UploadResponse)
async def upload(file: UploadFile = File(...)) -> UploadResponse:
    original_name = file.filename or "upload"
    suffix = Path(original_name).suffix.lower()
    if suffix not in ALLOWED:
        raise HTTPException(400, f"Unsupported file type: {suffix or '(none)'}")

    doc_id = uuid.uuid4().hex
    work_dir: Path = settings.data_dir / "uploads" / doc_id
    work_dir.mkdir(parents=True, exist_ok=True)
    src_path = work_dir / f"src{suffix}"

    async with aiofiles.open(src_path, "wb") as f:
        while chunk := await file.read(1 << 20):
            await f.write(chunk)

    log.info("upload received: %s -> %s", original_name, src_path)

    llm = LMStudioClient()
    try:
        result = await extract_contract(src_path, work_dir, llm)
    except Exception as e:
        log.exception("extraction failed")
        raise HTTPException(500, f"Extraction failed: {e}") from e

    return UploadResponse(
        document_id=doc_id,
        fields=result.fields,
        summary=result.summary,
        partial=result.partial,
        source_pages=result.source_pages,
        document_kind=result.document_kind,
        source_filename=original_name,
    )


@router.post("/save", response_model=SaveResponse)
async def save(req: SaveRequest) -> SaveResponse:
    repo = ContractRepository()
    new_id = repo.save(
        req.fields,
        summary=req.summary,
        source_filename=req.source_filename,
        document_kind=req.document_kind,
    )
    return SaveResponse(id=new_id)


@router.get("", response_model=list[ContractListItem])
async def list_contracts() -> list[ContractListItem]:
    repo = ContractRepository()
    out: list[ContractListItem] = []
    for r in repo.list_all():
        out.append(
            ContractListItem(
                id=r.id,
                created_at=r.created_at.isoformat(),
                source_filename=r.source_filename,
                document_type=r.document_type,
                document_number=r.document_number,
                document_date=r.document_date,
                supplier_name=r.supplier_name,
                customer_name=r.customer_name,
                amount=r.amount,
            )
        )
    return out
