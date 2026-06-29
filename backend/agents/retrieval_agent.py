"""Retrieval Agent — detects department, pulls top-K chunks from the vector store."""
import logging

from agents.router import detect_department
from config import settings
from vector.store import store

logger = logging.getLogger("company_brain.retrieval")


def retrieval_node(state: dict) -> dict:
    query = state["query"]
    dept = state.get("department") or detect_department(query)

    chunks = store.query(query, department=dept, k=settings.TOP_K)

    # Recall fallback: if a department filter returned nothing, widen the search.
    if not chunks and dept:
        logger.info("No hits in '%s' — widening to full corpus", dept)
        chunks = store.query(query, department=None, k=settings.TOP_K)

    logger.info("Retrieved %d chunk(s)", len(chunks))
    return {"department": dept, "retrieved": chunks}
