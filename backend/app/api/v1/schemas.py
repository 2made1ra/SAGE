from pydantic import BaseModel

from app.domain.contract.models import ContractFields


class UploadResponse(BaseModel):
    document_id: str
    fields: ContractFields
    summary: str | None
    partial: bool
    source_pages: int
    document_kind: str
    source_filename: str


class SaveRequest(BaseModel):
    fields: ContractFields
    summary: str | None = None
    document_kind: str = "text"
    source_filename: str | None = None


class SaveResponse(BaseModel):
    id: int


class ContractListItem(BaseModel):
    id: int
    created_at: str
    source_filename: str | None
    document_type: str | None
    document_number: str | None
    document_date: str | None
    supplier_name: str | None
    customer_name: str | None
    amount: str | None
