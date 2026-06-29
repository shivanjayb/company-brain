"""Company Brain — FastAPI backend.

Endpoints:
  GET    /health              service + connector status
  POST   /query               ask a question (runs the agent graph)
  POST   /ingest/pdf          upload + index a PDF
  POST   /ingest/notion       index Notion pages
  POST   /ingest/github       index a GitHub repo
  POST   /ingest/slack        index a Slack channel
  GET    /gaps                list knowledge gaps
  DELETE /gaps/{gap_id}       resolve / dismiss a gap
"""
import logging
import os
import tempfile

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from config import settings
from schemas import (
    GapsResponse, GithubIngestRequest, HealthResponse, IngestResponse,
    NotionIngestRequest, QueryRequest, QueryResponse, SlackIngestRequest,
)
from utils.logger import setup_logging

setup_logging()
logger = logging.getLogger("company_brain.api")

app = FastAPI(title="Company Brain API", version="1.0.0",
              description="AI knowledge agent across Notion, GitHub, Slack, and PDFs.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"] if settings.CORS_ORIGINS == "*" else settings.CORS_ORIGINS.split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Import the heavy modules after app creation so startup logs are clean
from agents.graph import run_query                      # noqa: E402
from connectors import (                                # noqa: E402
    github_connector, notion_connector, pdf_connector, slack_connector,
)
from utils import gap_tracker                           # noqa: E402
from vector.chunker import chunk_documents              # noqa: E402
from vector.store import store                          # noqa: E402


@app.middleware("http")
async def log_requests(request: Request, call_next):
    logger.info("→ %s %s", request.method, request.url.path)
    response = await call_next(request)
    logger.info("← %s %s [%d]", request.method, request.url.path, response.status_code)
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on %s: %s", request.url.path, exc)
    return JSONResponse(status_code=500, content={"error": "Internal server error",
                                                  "detail": str(exc)})


# ── Health ──────────────────────────────────────────────────
@app.get("/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok",
        total_documents=store.count(),
        llm_enabled=bool(settings.OPENAI_API_KEY),
        embedding_mode=store.embedding_mode,
        connectors={
            "pdf": True,
            "notion": bool(settings.NOTION_API_KEY),
            "github": True,                      # works on public repos w/o token
            "slack": bool(settings.SLACK_BOT_TOKEN),
        },
    )


# ── Query ───────────────────────────────────────────────────
@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest):
    try:
        result = run_query(req.question, req.department)
        return QueryResponse(**result)
    except Exception as e:
        logger.exception("Query failed")
        raise HTTPException(status_code=500, detail=f"Query failed: {e}")


# ── Ingestion ───────────────────────────────────────────────
def _ingest(docs: list[dict], source_label: str) -> IngestResponse:
    if not docs:
        return IngestResponse(status="empty", source=source_label, chunks_added=0,
                              message="No extractable content found.")
    chunks = chunk_documents(docs)
    added = store.add_documents(chunks)
    return IngestResponse(status="ok", source=source_label, chunks_added=added,
                          message=f"Indexed {added} chunk(s) from {len(docs)} document(s).")


@app.post("/ingest/pdf", response_model=IngestResponse)
async def ingest_pdf_endpoint(file: UploadFile = File(...),
                              department: str = "general"):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="File must be a .pdf")

    tmp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(await file.read())
            tmp_path = tmp.name
        docs = pdf_connector.ingest_pdf(tmp_path, source_name=file.filename,
                                        department=department)
        return _ingest(docs, file.filename)
    except Exception as e:
        logger.exception("PDF ingest failed")
        raise HTTPException(status_code=500, detail=f"PDF ingest failed: {e}")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.unlink(tmp_path)


@app.post("/ingest/notion", response_model=IngestResponse)
def ingest_notion_endpoint(req: NotionIngestRequest):
    try:
        docs = notion_connector.ingest_notion(req.page_id)
        return _ingest(docs, "Notion")
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Notion ingest failed")
        raise HTTPException(status_code=502, detail=f"Notion ingest failed: {e}")


@app.post("/ingest/github", response_model=IngestResponse)
def ingest_github_endpoint(req: GithubIngestRequest):
    try:
        docs = github_connector.ingest_github(req.repo)
        return _ingest(docs, f"GitHub: {req.repo}")
    except Exception as e:
        logger.exception("GitHub ingest failed")
        raise HTTPException(status_code=502, detail=f"GitHub ingest failed: {e}")


@app.post("/ingest/slack", response_model=IngestResponse)
def ingest_slack_endpoint(req: SlackIngestRequest):
    try:
        docs = slack_connector.ingest_slack(req.channel_id)
        return _ingest(docs, "Slack")
    except RuntimeError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.exception("Slack ingest failed")
        raise HTTPException(status_code=502, detail=f"Slack ingest failed: {e}")


# ── Gaps ────────────────────────────────────────────────────
@app.get("/gaps", response_model=GapsResponse)
def get_gaps():
    gaps = gap_tracker.list_gaps()
    return GapsResponse(
        gaps=gaps,
        total=len(gaps),
        total_failed_queries=sum(g["count"] for g in gaps),
    )


@app.delete("/gaps/{gap_id}")
def delete_gap(gap_id: int):
    if gap_tracker.delete_gap(gap_id):
        return {"status": "deleted", "id": gap_id}
    raise HTTPException(status_code=404, detail="Gap not found")


@app.get("/")
def root():
    return {"service": "Company Brain API", "docs": "/docs", "health": "/health"}
