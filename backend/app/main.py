"""Company Brain API."""
import logging
import shutil
import traceback
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

logger = logging.getLogger("company_brain")

from . import db, ingestion
from .agents import memory, workflow
from .agents.query_graph import ask
from .config import GEMINI_API_KEY, UPLOAD_DIR
from .connectors.pdf_connector import parse_pdf

app = FastAPI(title="Company Brain", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def startup():
    db.init_db()


def _run_or_502(fn, *args, **kwargs):
    """Run fn and convert any exception into an HTTP 500 whose body contains
    the REAL error message (not FastAPI's generic 'Internal Server Error').
    The full traceback is still printed to the backend terminal for debugging."""
    try:
        return fn(*args, **kwargs)
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Request failed: %s\n%s", e, traceback.format_exc())
        message = str(e) or type(e).__name__
        hint = ""
        low = message.lower()
        if "404" in message and ("not_found" in low or "not found" in low):
            hint = (" — this usually means ANSWER_MODEL/FAST_MODEL in .env is not a valid "
                    "model name for your key. Run scripts/list_gemini_models.py to see valid names.")
        elif "429" in message or "resource_exhausted" in low or "quota" in low:
            hint = " — you've hit the Gemini free-tier rate limit. Wait a minute and try again."
        elif "api key not valid" in low or "401" in message or "permission" in low:
            hint = " — check that GEMINI_API_KEY in .env is correct and has no extra spaces/quotes."
        raise HTTPException(500, f"{type(e).__name__}: {message}{hint}")


@app.get("/api/health")
def health():
    return {"ok": True, "gemini_key_configured": bool(GEMINI_API_KEY)}


# ---- query -------------------------------------------------------------------

class QueryRequest(BaseModel):
    question: str


@app.post("/api/query")
def query(req: QueryRequest):
    if not req.question.strip():
        raise HTTPException(400, "question is empty")
    if not GEMINI_API_KEY:
        raise HTTPException(500, "GEMINI_API_KEY is not configured — copy .env.example to .env")
    return _run_or_502(ask, req.question.strip())


# ---- ingestion -----------------------------------------------------------------

class SyncRequest(BaseModel):
    sources: list[str] | None = None
    run_workflows: bool = False


@app.post("/api/ingest/sync")
def sync(req: SyncRequest):
    if not GEMINI_API_KEY:
        raise HTTPException(500, "GEMINI_API_KEY is not configured")
    return _run_or_502(ingestion.sync, req.sources, run_workflows=req.run_workflows)


@app.post("/api/ingest/upload")
async def upload_pdf(file: UploadFile = File(...)):
    """Layer-2 demo: upload a PDF -> ingest -> summarize -> extract actions -> notify."""
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "only PDF files are supported")
    dest = UPLOAD_DIR / Path(file.filename).name
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    raw = parse_pdf(dest)
    if not raw["text"]:
        raise HTTPException(400, "could not extract any text from this PDF")
    return _run_or_502(ingestion.ingest_document, raw, run_workflow=True)


# ---- knowledge gaps --------------------------------------------------------------

@app.get("/api/gaps")
def gaps():
    return db.list_gaps()


@app.post("/api/gaps/{gap_id}/resolve")
def resolve_gap(gap_id: int):
    db.resolve_gap(gap_id)
    return {"ok": True}


# ---- decision memory ---------------------------------------------------------------

@app.get("/api/decisions")
def decisions():
    return db.list_decisions()


@app.get("/api/decisions/graph")
def decisions_graph():
    return memory.decision_graph()


# ---- sources / documents -------------------------------------------------------------

@app.get("/api/sources")
def sources():
    return ingestion.source_status()


@app.get("/api/documents")
def documents():
    return db.list_documents()


# ---- workflows -----------------------------------------------------------------------

@app.get("/api/workflows/events")
def workflow_events():
    return db.list_events()


@app.get("/api/workflows/actions")
def action_items():
    return db.list_action_items()


@app.post("/api/workflows/scan-deadlines")
def scan_deadlines():
    escalated = workflow.escalate_ownerless_deadlines()
    return {"escalated": len(escalated), "items": escalated}


# ---- dashboard -------------------------------------------------------------------------

@app.get("/api/stats")
def stats():
    return db.stats()
