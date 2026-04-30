from enum import StrEnum

from pydantic import BaseModel


class DocumentKind(StrEnum):
    TEXT = "text"
    SCAN = "scan"


class Page(BaseModel):
    number: int
    text: str


class ExtractedDocument(BaseModel):
    kind: DocumentKind
    pages: list[Page]

    @property
    def total_pages(self) -> int:
        return len(self.pages)

    def joined_text(self) -> str:
        return "\n\n".join(f"[p.{p.number}]\n{p.text}" for p in self.pages)
