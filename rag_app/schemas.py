from dataclasses import dataclass
from datetime import date
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator


class Clause(BaseModel):
    celex: str | None = None
    record_id: str | None = None
    clause_id: str
    act_id: str
    scope_tag: str
    title: str
    context: list[str]
    text: str
    language: Literal["en", "zh", "en-fr"]
    version_date: date | None = None
    version: str | None = None
    source_url: HttpUrl | None = None
    source_snapshot: str
    pdf_page: int | None = Field(default=None, ge=1)
    clause_hint: str | None = None
    designation: str | None = None
    source_type: str = "regulation"
    retrieval_role: Literal["evidence", "reference", "reviewed_standard"] = "evidence"
    review_status: Literal["extracted", "pending", "reviewed"] = "extracted"
    ocr_rotation: int | None = None

    @field_validator("clause_id", "title", "text", "act_id", "scope_tag")
    @classmethod
    def nonempty(cls, value):
        if not value.strip():
            raise ValueError("Expected non-empty clause field.")
        return value

    @property
    def key(self):
        return self.record_id or f"{self.celex}|{self.clause_id}"

    @property
    def location(self):
        if self.pdf_page is None:
            return self.clause_id
        location = f"PDF p. {self.pdf_page}"
        return location if self.clause_id.startswith("PDF p.") else f"{self.clause_id} · {location}"


@dataclass(frozen=True)
class Hit:
    clause: Clause
    method: Literal["exact", "bm25", "related", "hybrid"]
    score: float | None = None


@dataclass(frozen=True)
class Evidence:
    id: str
    hit: Hit

    @property
    def clause(self):
        return self.hit.clause


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")
    text: str
    evidence_ids: list[str] = Field(min_length=1)


class Draft(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: Literal["answered", "needs_product_info", "insufficient_evidence", "guidance"]
    claims: list[Claim]
    missing_information: list[str]
    message: str | None = None


class PassageSelection(BaseModel):
    model_config = ConfigDict(extra="forbid")
    passage_ids: list[str] = Field(max_length=5)


@dataclass(frozen=True)
class Passage:
    id: str
    evidence: Evidence
    text: str


@dataclass(frozen=True)
class Answer:
    draft: Draft
    candidates: list[Hit]
    evidence: list[Evidence]


class GenerationError(RuntimeError):
    """The model did not return a usable response."""
