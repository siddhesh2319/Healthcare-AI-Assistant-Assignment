from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class SourceItem(BaseModel):
    document: str
    score: float | None = None


class AskRequest(BaseModel):
    question: str = Field(
        ...,
        min_length=3,
        examples=["Can I refill my medication through telehealth?"],
    )


class AskResponse(BaseModel):
    route: Literal["rag", "appointment"]
    answer: str
    sources: list[SourceItem] = Field(default_factory=list)
    confidence: str
    available_slots: list[str] | None = None


class IngestResponse(BaseModel):
    message: str
    documents: int
    chunks: int
    collection: str


class HealthResponse(BaseModel):
    status: str
    model: str
    collection: str

