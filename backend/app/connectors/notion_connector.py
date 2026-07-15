"""Notion connector: pulls every page shared with the integration.

Uses the official REST API. Configure NOTION_TOKEN (internal integration
token) and share the target pages/databases with the integration in Notion.
"""
import requests

from ..config import NOTION_TOKEN

API = "https://api.notion.com/v1"
VERSION = "2022-06-28"


def _headers():
    return {"Authorization": f"Bearer {NOTION_TOKEN}", "Notion-Version": VERSION}


def configured() -> bool:
    return bool(NOTION_TOKEN)


def fetch() -> list[dict]:
    docs = []
    if not configured():
        return docs
    cursor = None
    pages = []
    while True:
        payload = {"filter": {"property": "object", "value": "page"}, "page_size": 50}
        if cursor:
            payload["start_cursor"] = cursor
        r = requests.post(f"{API}/search", headers=_headers(), json=payload, timeout=20)
        r.raise_for_status()
        data = r.json()
        pages.extend(data.get("results", []))
        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")

    for page in pages:
        title = _page_title(page)
        text = _page_text(page["id"])
        if not text.strip():
            continue
        docs.append({
            "doc_id": f"notion:{page['id']}",
            "title": title,
            "source": "notion",
            "url": page.get("url"),
            "updated": (page.get("last_edited_time") or "")[:10] or None,
            "text": text,
            "department": None,  # let the Extraction Agent classify
        })
    return docs


def _page_title(page) -> str:
    for prop in page.get("properties", {}).values():
        if prop.get("type") == "title":
            return "".join(t.get("plain_text", "") for t in prop["title"]) or "Untitled"
    return "Untitled"


def _page_text(block_id: str, depth: int = 0) -> str:
    if depth > 2:
        return ""
    parts = []
    cursor = None
    while True:
        params = {"page_size": 100}
        if cursor:
            params["start_cursor"] = cursor
        r = requests.get(f"{API}/blocks/{block_id}/children",
                         headers=_headers(), params=params, timeout=20)
        if not r.ok:
            break
        data = r.json()
        for block in data.get("results", []):
            btype = block.get("type")
            content = block.get(btype, {})
            rich = content.get("rich_text", [])
            line = "".join(t.get("plain_text", "") for t in rich)
            if line:
                prefix = "- " if "list_item" in btype else ""
                parts.append(prefix + line)
            if block.get("has_children"):
                parts.append(_page_text(block["id"], depth + 1))
        if not data.get("has_more"):
            break
        cursor = data.get("next_cursor")
    return "\n".join(p for p in parts if p)
