from pydantic import BaseModel, Field


class ContractFields(BaseModel):
    """Strict schema for fields extracted from a Russian contract document.

    All fields are optional: missing values must be `null`, never invented.
    Numeric-looking fields (amount, vat, accounts) are kept as strings to
    preserve original formatting (spaces, currency markers, leading zeros).
    """

    document_type: str | None = None
    document_number: str | None = None
    document_date: str | None = None
    supplier_name: str | None = None
    customer_name: str | None = None
    service_date: str | None = None
    amount: str | None = None
    vat: str | None = None
    valid_until: str | None = None
    supplier_inn: str | None = None
    supplier_kpp: str | None = None
    supplier_bik: str | None = None
    supplier_account: str | None = None
    customer_inn: str | None = None
    customer_kpp: str | None = None
    customer_bik: str | None = None
    customer_account: str | None = None


class ExtractionResult(BaseModel):
    fields: ContractFields
    summary: str | None = None
    partial: bool = False
    source_pages: int = 0
    document_kind: str = "text"  # "text" | "scan"


def merge_fields(primary: ContractFields, secondary: ContractFields) -> ContractFields:
    """Merge two field sets, preferring non-empty values from `primary`."""
    out: dict[str, str | None] = {}
    for name in ContractFields.model_fields:
        a = getattr(primary, name)
        b = getattr(secondary, name)
        out[name] = a if a not in (None, "") else b
    return ContractFields(**out)
