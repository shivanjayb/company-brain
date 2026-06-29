"""LangGraph orchestration: START → Retrieval Agent → Query Agent → END.

Falls back to a plain sequential run if LangGraph is unavailable, so the
pipeline never hard-fails on a version mismatch.
"""
import logging

from agents.query_agent import query_node
from agents.retrieval_agent import retrieval_node
from agents.state import AgentState
from utils.gap_tracker import log_gap

logger = logging.getLogger("company_brain.graph")

_compiled = None
try:
    from langgraph.graph import END, START, StateGraph

    _g = StateGraph(AgentState)
    _g.add_node("retrieval", retrieval_node)
    _g.add_node("query", query_node)
    _g.add_edge(START, "retrieval")
    _g.add_edge("retrieval", "query")
    _g.add_edge("query", END)
    _compiled = _g.compile()
    logger.info("LangGraph compiled: START → retrieval → query → END")
except Exception as e:
    logger.warning("LangGraph unavailable (%s) — using sequential fallback", e)


def run_query(question: str, department: str | None = None) -> dict:
    init: AgentState = {
        "query": question,
        "department": department,
        "retrieved": [],
        "answer": "",
        "confidence": 0,
        "sources": [],
        "is_gap": False,
    }

    if _compiled:
        state = _compiled.invoke(init)
    else:
        state = {**init, **retrieval_node(init)}
        state = {**state, **query_node(state)}

    if state.get("is_gap"):
        log_gap(question, state.get("department") or "General")

    return {
        "answer": state["answer"],
        "confidence": state["confidence"],
        "department": state.get("department"),
        "sources": state["sources"],
        "is_knowledge_gap": state["is_gap"],
    }
