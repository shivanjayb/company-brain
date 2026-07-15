"""Memory Agent.

Maintains the organizational decision memory: stores decision nodes (in SQLite
for structure + Chroma for semantic recall), retrieves historical context for
new queries, and builds the decision graph (edges = shared topic tags).
"""
from .. import db
from ..vectorstore import add_decision, search_decisions


def remember_decisions(doc_id: str, department: str, decisions: list[dict]):
    """Persist decisions extracted from a document."""
    for d in decisions:
        did = db.save_decision(
            doc_id=doc_id,
            what=d.get("what", ""),
            when_=d.get("when", ""),
            who=d.get("who", ""),
            why=d.get("why", ""),
            rejected=d.get("rejected_alternatives", []),
            tags=[t.lower() for t in d.get("tags", [])],
            department=department,
        )
        add_decision(
            did,
            f"{d.get('what','')} — {d.get('why','')}",
            {"doc_id": doc_id, "department": department},
        )


def recall(question: str, min_similarity: float = 0.25) -> list[dict]:
    """Return decisions relevant to a question, joined with their full records."""
    hits = [h for h in search_decisions(question, n=3) if h["similarity"] >= min_similarity]
    if not hits:
        return []
    by_id = {d["id"]: d for d in db.list_decisions()}
    out = []
    for h in hits:
        d = by_id.get(h["id"])
        if d:
            out.append({**d, "similarity": round(h["similarity"], 3)})
    return out


def decision_graph() -> dict:
    """Nodes = decisions; an edge links two decisions sharing at least one tag."""
    decisions = db.list_decisions()
    nodes = [
        {
            "id": d["id"],
            "what": d["what"],
            "when": d["when_"],
            "who": d["who"],
            "why": d["why"],
            "rejected_alternatives": d["rejected_alternatives"],
            "tags": d["tags"],
            "department": d["department"],
        }
        for d in decisions
    ]
    edges = []
    for i in range(len(decisions)):
        for j in range(i + 1, len(decisions)):
            shared = set(decisions[i]["tags"]) & set(decisions[j]["tags"])
            if shared:
                edges.append({
                    "source": decisions[i]["id"],
                    "target": decisions[j]["id"],
                    "tags": sorted(shared),
                })
    return {"nodes": nodes, "edges": edges}
