"""SQLite persistence for documents, gaps, decisions, action items and events."""
import json
import sqlite3
import uuid
from contextlib import contextmanager
from datetime import datetime, timezone

from .config import SQLITE_PATH

_SCHEMA = """
CREATE TABLE IF NOT EXISTS documents (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    source TEXT NOT NULL,          -- local | pdf | github | notion | slack
    department TEXT NOT NULL,
    url TEXT,
    updated TEXT,                  -- last-updated timestamp of the source doc
    ingested_at TEXT NOT NULL,
    chunk_count INTEGER NOT NULL DEFAULT 0,
    summary TEXT
);
CREATE TABLE IF NOT EXISTS gaps (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    department TEXT,
    confidence REAL,
    status TEXT NOT NULL DEFAULT 'open',   -- open | resolved
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS decisions (
    id TEXT PRIMARY KEY,
    doc_id TEXT,
    what TEXT NOT NULL,
    when_ TEXT,
    who TEXT,
    why TEXT,
    rejected_alternatives TEXT,    -- JSON list
    tags TEXT,                     -- JSON list, used to link the decision graph
    department TEXT,
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS action_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    doc_id TEXT,
    description TEXT NOT NULL,
    owner TEXT,
    deadline TEXT,
    status TEXT NOT NULL DEFAULT 'open',
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS workflow_events (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    type TEXT NOT NULL,            -- summary | notification | escalation | sync
    detail TEXT NOT NULL,          -- JSON
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS queries (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    question TEXT NOT NULL,
    department TEXT,
    confidence REAL,
    created_at TEXT NOT NULL
);
"""


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


@contextmanager
def conn():
    c = sqlite3.connect(SQLITE_PATH)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()


def init_db():
    with conn() as c:
        c.executescript(_SCHEMA)


# ---- documents -------------------------------------------------------------

def upsert_document(doc_id, title, source, department, url, updated, chunk_count, summary=""):
    with conn() as c:
        c.execute(
            """INSERT INTO documents (id,title,source,department,url,updated,ingested_at,chunk_count,summary)
               VALUES (?,?,?,?,?,?,?,?,?)
               ON CONFLICT(id) DO UPDATE SET title=excluded.title, department=excluded.department,
                 url=excluded.url, updated=excluded.updated, ingested_at=excluded.ingested_at,
                 chunk_count=excluded.chunk_count, summary=excluded.summary""",
            (doc_id, title, source, department, url, updated, now(), chunk_count, summary),
        )


def list_documents():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM documents ORDER BY ingested_at DESC")]


# ---- gaps ------------------------------------------------------------------

def log_gap(question, department, confidence):
    with conn() as c:
        cur = c.execute(
            "INSERT INTO gaps (question, department, confidence, created_at) VALUES (?,?,?,?)",
            (question, department, confidence, now()),
        )
        return cur.lastrowid


def list_gaps():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM gaps ORDER BY created_at DESC")]


def resolve_gap(gap_id):
    with conn() as c:
        c.execute("UPDATE gaps SET status='resolved' WHERE id=?", (gap_id,))


# ---- decisions ---------------------------------------------------------------

def save_decision(doc_id, what, when_, who, why, rejected, tags, department):
    did = "dec_" + uuid.uuid4().hex[:10]
    with conn() as c:
        c.execute(
            """INSERT INTO decisions (id,doc_id,what,when_,who,why,rejected_alternatives,tags,department,created_at)
               VALUES (?,?,?,?,?,?,?,?,?,?)""",
            (did, doc_id, what, when_, who, why, json.dumps(rejected), json.dumps(tags), department, now()),
        )
    return did


def list_decisions():
    with conn() as c:
        rows = [dict(r) for r in c.execute("SELECT * FROM decisions ORDER BY created_at DESC")]
    for r in rows:
        r["rejected_alternatives"] = json.loads(r["rejected_alternatives"] or "[]")
        r["tags"] = json.loads(r["tags"] or "[]")
    return rows


def clear_doc_extractions(doc_id):
    """Remove prior extractions before re-ingesting a document."""
    with conn() as c:
        c.execute("DELETE FROM decisions WHERE doc_id=?", (doc_id,))
        c.execute("DELETE FROM action_items WHERE doc_id=?", (doc_id,))


# ---- action items ------------------------------------------------------------

def save_action_item(doc_id, description, owner, deadline):
    with conn() as c:
        c.execute(
            "INSERT INTO action_items (doc_id, description, owner, deadline, created_at) VALUES (?,?,?,?,?)",
            (doc_id, description, owner, deadline, now()),
        )


def list_action_items():
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM action_items ORDER BY created_at DESC")]


# ---- workflow events ----------------------------------------------------------

def log_event(type_, detail: dict):
    with conn() as c:
        c.execute(
            "INSERT INTO workflow_events (type, detail, created_at) VALUES (?,?,?)",
            (type_, json.dumps(detail), now()),
        )


def list_events(limit=50):
    with conn() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT * FROM workflow_events ORDER BY id DESC LIMIT ?", (limit,))]
    for r in rows:
        r["detail"] = json.loads(r["detail"])
    return rows


# ---- queries -------------------------------------------------------------------

def log_query(question, department, confidence):
    with conn() as c:
        c.execute(
            "INSERT INTO queries (question, department, confidence, created_at) VALUES (?,?,?,?)",
            (question, department, confidence, now()),
        )


def stats():
    with conn() as c:
        docs = c.execute("SELECT COUNT(*) n FROM documents").fetchone()["n"]
        by_source = {r["source"]: r["n"] for r in c.execute(
            "SELECT source, COUNT(*) n FROM documents GROUP BY source")}
        gaps_open = c.execute("SELECT COUNT(*) n FROM gaps WHERE status='open'").fetchone()["n"]
        gaps_by_dept = {r["department"] or "General": r["n"] for r in c.execute(
            "SELECT department, COUNT(*) n FROM gaps WHERE status='open' GROUP BY department")}
        decisions = c.execute("SELECT COUNT(*) n FROM decisions").fetchone()["n"]
        actions_open = c.execute(
            "SELECT COUNT(*) n FROM action_items WHERE status='open'").fetchone()["n"]
        queries_total = c.execute("SELECT COUNT(*) n FROM queries").fetchone()["n"]
        avg_conf = c.execute("SELECT AVG(confidence) a FROM queries").fetchone()["a"]
    return {
        "documents": docs,
        "documents_by_source": by_source,
        "gaps_open": gaps_open,
        "gaps_by_department": gaps_by_dept,
        "decisions": decisions,
        "action_items_open": actions_open,
        "queries_total": queries_total,
        "avg_confidence": round(avg_conf, 3) if avg_conf is not None else None,
    }
