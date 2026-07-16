"""Ingestion Agent.

Pulls raw documents from every configured connector, runs the Extraction Agent
on each, chunks + embeds the content into the vector store, persists structured
entities (decisions, action items), and hands new documents to the Workflow
Agent. Triggered via the "Sync now" endpoint (webhook-driven in production).
"""
from langchain_text_splitters import RecursiveCharacterTextSplitter

from . import db
from .agents import extraction, memory, workflow
from .connectors import github_connector, local_docs, notion_connector, pdf_connector, slack_connector

_splitter = RecursiveCharacterTextSplitter(chunk_size=1200, chunk_overlap=150)

CONNECTORS = {
    "local": (local_docs.fetch, lambda: True),
    "pdf": (pdf_connector.fetch, lambda: True),
    "github": (github_connector.fetch, github_connector.configured),
    "notion": (notion_connector.fetch, notion_connector.configured),
    "slack": (slack_connector.fetch, slack_connector.configured),
}


def sync(sources: list[str] | None = None, run_workflows: bool = False) -> dict:
    """Ingest all (or the named) sources. Returns per-source counts."""
    results = {}
    known_docs = {d["id"]: d for d in db.list_documents()}
    for name, (fetch, is_configured) in CONNECTORS.items():
        if sources and name not in sources:
            continue
        if not is_configured():
            results[name] = {"status": "not_configured", "documents": 0}
            continue
        try:
            raw_docs = fetch()
        except Exception as e:
            results[name] = {"status": f"error: {e}", "documents": 0}
            continue
        count = 0
        failed = 0
        for raw in raw_docs:
            existing = known_docs.get(raw["doc_id"])
            if existing and existing["updated"] == raw.get("updated"):
                count += 1
                continue
            is_new = existing is None
            try:
                ingest_document(raw, run_workflow=run_workflows and is_new)
                count += 1
            except Exception as e:
                # One flaky Gemini call must not abort the whole sync.
                failed += 1
                print(f"[sync] skipped {raw['doc_id']}: {e}")
        status = "ok" if failed == 0 else f"ok ({failed} skipped — retry sync)"
        results[name] = {"status": status, "documents": count}
    db.log_event("sync", {"results": results})
    return results


def ingest_document(raw: dict, run_workflow: bool = False) -> dict:
    """Full pipeline for one document: extract -> chunk/embed -> persist -> workflow."""
    from .vectorstore import add_chunks  # deferred: chroma loads its embedder lazily

    extracted = extraction.extract(raw["title"], raw["source"], raw["text"])
    department = raw.get("department") or extracted.get("department") or "General"

    chunks = _splitter.split_text(raw["text"]) or [raw["text"]]
    n = add_chunks(raw["doc_id"], chunks, {
        "title": raw["title"],
        "source": raw["source"],
        "url": raw.get("url") or "",
        "updated": raw.get("updated") or "",
        "department": department,
    })

    db.upsert_document(
        raw["doc_id"], raw["title"], raw["source"], department,
        raw.get("url"), raw.get("updated"), n, extracted.get("summary", ""),
    )

    # Refresh structured entities for this document.
    db.clear_doc_extractions(raw["doc_id"])
    memory.remember_decisions(raw["doc_id"], department, extracted.get("decisions", []))
    for item in extracted.get("action_items", []):
        db.save_action_item(raw["doc_id"], item.get("description", ""),
                            item.get("owner", ""), item.get("deadline", ""))

    notification = None
    if run_workflow:
        notification = workflow.run_document_workflow(
            raw["doc_id"], raw["title"], department,
            extracted.get("summary", ""), extracted.get("action_items", []),
        )

    return {
        "doc_id": raw["doc_id"],
        "title": raw["title"],
        "department": department,
        "chunks": n,
        "summary": extracted.get("summary", ""),
        "decisions": extracted.get("decisions", []),
        "action_items": extracted.get("action_items", []),
        "notification": notification,
    }


def source_status() -> list[dict]:
    docs = db.list_documents()
    by_source = {}
    for d in docs:
        s = by_source.setdefault(d["source"], {"documents": 0, "last_ingested": None})
        s["documents"] += 1
        if not s["last_ingested"] or d["ingested_at"] > s["last_ingested"]:
            s["last_ingested"] = d["ingested_at"]
    out = []
    for name, (_, is_configured) in CONNECTORS.items():
        info = by_source.get(name, {"documents": 0, "last_ingested": None})
        out.append({
            "name": name,
            "configured": is_configured(),
            "documents": info["documents"],
            "last_ingested": info["last_ingested"],
        })
    return out
