"""Shared state passed between agents in the graph."""
from typing import Optional, TypedDict


class AgentState(TypedDict):
    query: str
    department: Optional[str]
    retrieved: list          # [{content, metadata, distance}]
    answer: str
    confidence: int
    sources: list            # [{name, platform, page, updated}]
    is_gap: bool
