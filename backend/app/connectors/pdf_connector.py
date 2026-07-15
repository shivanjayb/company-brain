"""PDF connector: parses uploaded PDFs (and bundled sample PDFs) with pdfplumber."""
from datetime import datetime, timezone
from pathlib import Path

import pdfplumber

from ..config import SEED_PDF_DIR, UPLOAD_DIR


def parse_pdf(path: Path) -> dict:
    with pdfplumber.open(path) as pdf:
        text = "\n\n".join(page.extract_text() or "" for page in pdf.pages)
    mtime = datetime.fromtimestamp(path.stat().st_mtime, tz=timezone.utc)
    return {
        "doc_id": f"pdf:{path.stem}",
        "title": path.stem.replace("_", " ").replace("-", " ").title(),
        "source": "pdf",
        "url": None,
        "updated": mtime.date().isoformat(),
        "text": text.strip(),
        "department": None,
    }


def fetch() -> list[dict]:
    """All PDFs currently in the uploads dir and the bundled sample dir."""
    docs = []
    for folder in (UPLOAD_DIR, SEED_PDF_DIR):
        if not folder.exists():
            continue
        for path in sorted(Path(folder).glob("*.pdf")):
            try:
                doc = parse_pdf(path)
                if doc["text"]:
                    docs.append(doc)
            except Exception:
                continue
    return docs
