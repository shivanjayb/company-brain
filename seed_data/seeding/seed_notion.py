"""Push the seed markdown docs into a Notion workspace.

Setup:
 1. Create a (free) Notion workspace + an internal integration at
    https://www.notion.so/my-integrations -> copy the token into .env (NOTION_TOKEN).
 2. Create one parent page (e.g. "Nimbus Labs Wiki") and connect the integration
    to it (page menu -> Connections -> your integration).
 3. Run: backend/.venv/bin/python seed_data/seeding/seed_notion.py <parent_page_id>

The parent page id is the 32-char hex part of the page URL.
"""
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.config import NOTION_TOKEN  # noqa: E402
from app.connectors.local_docs import _parse_frontmatter  # noqa: E402

API = "https://api.notion.com/v1"
HEADERS = {"Authorization": f"Bearer {NOTION_TOKEN}", "Notion-Version": "2022-06-28"}
DOCS = Path(__file__).resolve().parents[1] / "docs"


def md_to_blocks(body: str) -> list[dict]:
    blocks = []
    for line in body.splitlines():
        line = line.rstrip()
        if not line:
            continue
        if m := re.match(r"^(#{1,3})\s+(.*)", line):
            level = len(m.group(1))
            blocks.append({f"heading_{level}": {"rich_text": _rt(m.group(2))},
                           "type": f"heading_{level}"})
        elif re.match(r"^[-*]\s+", line):
            blocks.append({"bulleted_list_item": {"rich_text": _rt(re.sub(r"^[-*]\s+", "", line))},
                           "type": "bulleted_list_item"})
        else:
            blocks.append({"paragraph": {"rich_text": _rt(line)}, "type": "paragraph"})
    return blocks[:100]  # Notion caps children per request


def _rt(text: str) -> list[dict]:
    clean = re.sub(r"\*\*(.+?)\*\*", r"\1", text)[:2000]
    return [{"type": "text", "text": {"content": clean}}]


def main(parent_page_id: str):
    for path in sorted(DOCS.glob("*.md")):
        meta, body = _parse_frontmatter(path.read_text())
        r = requests.post(f"{API}/pages", headers=HEADERS, json={
            "parent": {"page_id": parent_page_id},
            "properties": {"title": {"title": _rt(meta.get("title", path.stem))}},
            "children": md_to_blocks(body),
        }, timeout=30)
        print(path.name, "->", r.status_code, r.json().get("url", r.text[:120]))


if __name__ == "__main__":
    if not NOTION_TOKEN:
        sys.exit("Set NOTION_TOKEN in .env first")
    if len(sys.argv) != 2:
        sys.exit("Usage: python seed_notion.py <parent_page_id>")
    main(sys.argv[1].replace("-", ""))
