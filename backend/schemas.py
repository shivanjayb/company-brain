"""Pydantic request/response models — validation happens here."""
from typing import Optional
from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    question: str = Field(..., min_length=2, max_length=2000)
    department: Optional[str] = None


class SourceRef(BaseModel):
    name: str
    platform: str
    page: str = ""
    updated: str = ""


class QueryResponse(BaseModel):
    answer: str
    confidence: int
    department: Optional[str] = None
    sources: list[SourceRef] = []
    is_knowledge_gap: bool = False


class IngestResponse(BaseModel):
    status: str
    source: str
    chunks_added: int
    message: str


class NotionIngestRequest(BaseModel):
    page_id: Optional[str] = None      # single page, or omit to search all shared pages


class GithubIngestRequest(BaseModel):
    repo: str = Field(..., description="owner/repo, e.g. octocat/Hello-World")


class SlackIngestRequest(BaseModel):
    channel_id: str = Field(..., min_length=3)


class Gap(BaseModel):
    id: int
    query: str
    count: int
    department: str
    date: str
    severity: str


class GapsResponse(BaseModel):
    gaps: list[Gap]
    total: int
    total_failed_queries: int


class HealthResponse(BaseModel):
    status: str
    total_documents: int
    llm_enabled: bool
    embedding_mode: str
    connectors: dict
