from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class QueryFilters(BaseModel):
    company: str | None = None
    year: int | None = None
    quarter: str | None = None
    document_type: str | None = None


class QueryRequest(BaseModel):
    query: str = Field(..., min_length=3)
    top_k: int | None = Field(default=None, ge=1, le=20)
    filters: QueryFilters | None = None
    web_search_enabled: bool = Field(default=True, description="Enable web search agent for augmented answers")
    answer_mode: str = Field(default="medium", description="Answer depth: easy, medium, or advanced")


class CitationOut(BaseModel):
    source_id: str
    label: str


class WebSourceOut(BaseModel):
    title: str
    url: str
    snippet: str


class RetrievedChunkOut(BaseModel):
    source_id: str
    score: float
    text_preview: str
    metadata: dict[str, Any]


class QueryResponse(BaseModel):
    answer: str
    key_points: list[str]
    citations: list[CitationOut]
    retrieved: list[RetrievedChunkOut]
    limitations: list[str]
    refused: bool
    latency_ms: float
    faithfulness: float
    relevance: float
    llm_used: bool = Field(default=True, description="False when AI synthesis was unavailable and fallback excerpts were returned")
    web_sources: list[WebSourceOut] = Field(default_factory=list, description="Web search results used to augment the answer")


class IngestRequest(BaseModel):
    json_file: str | None = None


class IngestResponse(BaseModel):
    status: str
    details: dict[str, Any]

