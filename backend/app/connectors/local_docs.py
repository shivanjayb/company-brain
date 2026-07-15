"""Local seed-document connector — the zero-credential demo mode.

Reads markdown files from seed_data/docs with a simple frontmatter block:

    ---
    title: Leave & PTO Policy
    department: HR
    updated: 2026-06-01
    url: https://example.com/optional
    ---
"""
from pathlib import Path

from ..config import SEED_DOCS_DIR


def _parse_frontmatter(raw: str) -> tuple[dict, str]:
    meta = {}
    body = raw
    if raw.startswith("---"):
        parts = raw.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].strip().splitlines():
                if ":" in line:
                    k, v = line.split(":", 1)
                    meta[k.strip().lower()] = v.strip()
            body = parts[2].strip()
    return meta, body


def fetch() -> list[dict]:
    docs = []
    if not SEED_DOCS_DIR.exists():
        return docs
    for path in sorted(Path(SEED_DOCS_DIR).glob("*.md")):
        meta, body = _parse_frontmatter(path.read_text(encoding="utf-8"))
        docs.append({
            "doc_id": f"local:{path.stem}",
            "title": meta.get("title", path.stem.replace("-", " ").title()),
            "source": "local",
            "url": meta.get("url") or None,
            "updated": meta.get("updated"),
            "text": body,
            "department": meta.get("department"),
        })
    return docs
