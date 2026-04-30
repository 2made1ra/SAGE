from app.domain.contract.models import ContractFields
from app.infrastructure.persistence.db import get_session
from app.infrastructure.persistence.models import ContractRecord


class ContractRepository:
    def save(
        self,
        fields: ContractFields,
        *,
        summary: str | None,
        source_filename: str | None,
        document_kind: str,
    ) -> int:
        record = ContractRecord(
            source_filename=source_filename,
            document_kind=document_kind,
            summary=summary,
            **fields.model_dump(),
        )
        with get_session() as s:
            s.add(record)
            s.commit()
            s.refresh(record)
            return record.id

    def list_all(self) -> list[ContractRecord]:
        with get_session() as s:
            return list(s.query(ContractRecord).order_by(ContractRecord.id.desc()).all())
