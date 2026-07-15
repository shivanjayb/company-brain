"""Central configuration. Everything comes from the environment (.env)."""
import os
from pathlib import Path

from dotenv import load_dotenv

# Load .env from the repo root (two levels up from this file) or backend/
_ROOT = Path(__file__).resolve().parents[2]
load_dotenv(_ROOT / ".env")
load_dotenv(_ROOT / "backend" / ".env")

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

ANSWER_MODEL = os.getenv("ANSWER_MODEL", "gemini-flash-latest")
FAST_MODEL = os.getenv("FAST_MODEL", "gemini-flash-latest")

GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", "")
GITHUB_REPOS = [r.strip() for r in os.getenv("GITHUB_REPOS", "").split(",") if r.strip()]

NOTION_TOKEN = os.getenv("NOTION_TOKEN", "")

SLACK_BOT_TOKEN = os.getenv("SLACK_BOT_TOKEN", "")
SLACK_NOTIFY_CHANNEL = os.getenv("SLACK_NOTIFY_CHANNEL", "general")
SLACK_WEBHOOK_URL = os.getenv("SLACK_WEBHOOK_URL", "")

GAP_CONFIDENCE_THRESHOLD = float(os.getenv("GAP_CONFIDENCE_THRESHOLD", "0.45"))

DEPARTMENTS = ["HR", "Engineering", "Finance", "Product", "General"]

# Filesystem layout
BACKEND_DIR = _ROOT / "backend"
DATA_DIR = BACKEND_DIR / "data"
CHROMA_DIR = DATA_DIR / "chroma"
UPLOAD_DIR = DATA_DIR / "uploads"
SQLITE_PATH = DATA_DIR / "brain.db"
SEED_DOCS_DIR = _ROOT / "seed_data" / "docs"
SEED_PDF_DIR = _ROOT / "seed_data" / "pdfs"

for d in (DATA_DIR, CHROMA_DIR, UPLOAD_DIR):
    d.mkdir(parents=True, exist_ok=True)
