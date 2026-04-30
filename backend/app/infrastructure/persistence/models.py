from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.persistence.db import Base


class ContractRecord(Base):
    __tablename__ = "contracts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, nullable=False
    )
    source_filename: Mapped[str | None] = mapped_column(String(512))
    document_kind: Mapped[str] = mapped_column(String(16), default="text")

    document_type: Mapped[str | None] = mapped_column(String(256))
    document_number: Mapped[str | None] = mapped_column(String(256))
    document_date: Mapped[str | None] = mapped_column(String(64))
    supplier_name: Mapped[str | None] = mapped_column(String(512))
    customer_name: Mapped[str | None] = mapped_column(String(512))
    service_date: Mapped[str | None] = mapped_column(String(64))
    amount: Mapped[str | None] = mapped_column(String(128))
    vat: Mapped[str | None] = mapped_column(String(128))
    valid_until: Mapped[str | None] = mapped_column(String(64))
    supplier_inn: Mapped[str | None] = mapped_column(String(32))
    supplier_kpp: Mapped[str | None] = mapped_column(String(32))
    supplier_bik: Mapped[str | None] = mapped_column(String(32))
    supplier_account: Mapped[str | None] = mapped_column(String(64))
    customer_inn: Mapped[str | None] = mapped_column(String(32))
    customer_kpp: Mapped[str | None] = mapped_column(String(32))
    customer_bik: Mapped[str | None] = mapped_column(String(32))
    customer_account: Mapped[str | None] = mapped_column(String(64))

    summary: Mapped[str | None] = mapped_column(Text)
