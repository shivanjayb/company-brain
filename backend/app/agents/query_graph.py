"""Query Agent — a LangGraph pipeline.

classify -> retrieve -> recall_memory -> generate -> gap_check

Every answer carries a confidence score, exact sources with links and
last-updated timestamps, and any related historical decisions. Questions the
knowledge base cannot answer are logged as knowledge gaps instead of being
swallowed by an "I don't know".
"""
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from .. import db
from ..config import ANSWER_MODEL, DEPARTMENTS, FAST_MODEL, GAP_CONFIDENCE_THRESHOLD
from ..llm import complete_json
from ..vectorstore import search_docs
from . import memory


class QueryState(TypedDict, total=False):
    question: str
    department: str
    hits: list
    related_decisions: list
    answer: str
    confidence: float
    sources: list
    gap_logged: bool


# --- nodes -------------------------------------------------------------------

_CLASSIFY_SCHEMA = {
    "type": "object",
    "properties": {"department": {"type": "string", "enum": DEPARTMENTS}},
    "required": ["department"],
    "additionalProperties": False,
}


def classify(state: QueryState) -> QueryState:
    """Department-aware routing: decide which slice of the knowledge base to search."""
    out = complete_json(
        FAST_MODEL,
        "Classify which department of a company can best answer this employee "
        "question. Use General only for cross-cutting or company-wide questions.",
        state["question"],
        _CLASSIFY_SCHEMA,
        max_tokens=100,
    )
    return {"department": out.get("department", "General")}


def retrieve(state: QueryState) -> QueryState:
    hits = search_docs(state["question"], department=state.get("department"), n=8)
    return {"hits": hits}


def recall_memory(state: QueryState) -> QueryState:
    return {"related_decisions": memory.recall(state["question"])}


_ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string"},
        "confidence": {"type": "number"},
        "used_chunk_ids": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["answer", "confidence", "used_chunk_ids"],
    "additionalProperties": False,
}

_ANSWER_SYSTEM = """You are Company Brain, the organizational memory of the company. \
Answer the employee's question using ONLY the provided context chunks and decision records.

Rules:
- Answer concisely and concretely; quote specific numbers, dates and policy values.
- If two sources conflict, prefer the one with the more recent "updated" timestamp and \
say explicitly that an older document disagrees.
- confidence is 0.0-1.0: how fully the context answers the question. If the context \
does not contain the answer, say so plainly, set confidence below 0.3 and return an \
empty used_chunk_ids list. Never invent an answer.
- used_chunk_ids: the ids of the chunks you actually relied on."""


def generate(state: QueryState) -> QueryState:
    hits = state.get("hits", [])
    context_parts = []
    for h in hits:
        m = h["metadata"]
        context_parts.append(
            f"[chunk id={h['id']} | title={m.get('title')} | source={m.get('source')} "
            f"| updated={m.get('updated')} | department={m.get('department')}]\n{h['text']}"
        )
    for d in state.get("related_decisions", []):
        context_parts.append(
            f"[decision record] {d['what']} (when: {d['when_']}, who: {d['who']}). "
            f"Why: {d['why']}. Rejected alternatives: {', '.join(d['rejected_alternatives']) or 'none'}"
        )
    context = "\n\n".join(context_parts) if context_parts else "(no relevant context found)"

    out = complete_json(
        ANSWER_MODEL,
        _ANSWER_SYSTEM,
        f"Question: {state['question']}\n\nContext:\n{context}",
        _ANSWER_SCHEMA,
        max_tokens=1500,
    )

    used = set(out.get("used_chunk_ids", []))
    used_hits = [h for h in hits if h["id"] in used] or hits[:3]
    # Blend the model's self-assessment with retrieval similarity.
    model_conf = max(0.0, min(1.0, float(out.get("confidence", 0))))
    retr_conf = max((h["similarity"] for h in used_hits), default=0.0) if hits else 0.0
    confidence = round(0.65 * model_conf + 0.35 * retr_conf, 3)
    if not hits:
        confidence = round(min(confidence, 0.15), 3)

    # Deduplicate sources per document.
    sources, seen = [], set()
    for h in used_hits:
        m = h["metadata"]
        if m.get("doc_id") in seen:
            continue
        seen.add(m.get("doc_id"))
        sources.append({
            "doc_id": m.get("doc_id"),
            "title": m.get("title"),
            "source": m.get("source"),
            "url": m.get("url") or None,
            "updated": m.get("updated"),
            "department": m.get("department"),
            "similarity": round(h["similarity"], 3),
        })
    return {"answer": out.get("answer", ""), "confidence": confidence, "sources": sources}


def gap_check(state: QueryState) -> QueryState:
    """Knowledge Gap Detection: unanswerable questions become dashboard entries."""
    conf = state.get("confidence", 0.0)
    db.log_query(state["question"], state.get("department"), conf)
    if conf < GAP_CONFIDENCE_THRESHOLD:
        db.log_gap(state["question"], state.get("department"), conf)
        return {"gap_logged": True}
    return {"gap_logged": False}


# --- graph --------------------------------------------------------------------

def build_query_graph():
    g = StateGraph(QueryState)
    g.add_node("classify", classify)
    g.add_node("retrieve", retrieve)
    g.add_node("recall_memory", recall_memory)
    g.add_node("generate", generate)
    g.add_node("gap_check", gap_check)
    g.add_edge(START, "classify")
    g.add_edge("classify", "retrieve")
    g.add_edge("retrieve", "recall_memory")
    g.add_edge("recall_memory", "generate")
    g.add_edge("generate", "gap_check")
    g.add_edge("gap_check", END)
    return g.compile()


_graph = None


def ask(question: str) -> dict:
    global _graph
    if _graph is None:
        _graph = build_query_graph()
    result = _graph.invoke({"question": question})
    return {
        "question": question,
        "department": result.get("department"),
        "answer": result.get("answer"),
        "confidence": result.get("confidence"),
        "sources": result.get("sources", []),
        "related_decisions": [
            {k: v for k, v in d.items() if k != "doc_id"}
            for d in result.get("related_decisions", [])
        ],
        "gap_logged": result.get("gap_logged", False),
    }
