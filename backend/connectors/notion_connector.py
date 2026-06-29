"""Notion connector — pulls page content via the official Notion API."""
import logging

from config import settings

logger = logging.getLogger("company_brain.connector.notion")


def _client():
    if not settings.NOTION_API_KEY:
        raise RuntimeError("NOTION_API_KEY not configured")
    from notion_client import Client
    return Client(auth=settings.NOTION_API_KEY)


def _rich_text(blocks: list) -> str:
    return "".join(rt.get("plain_text", "") for rt in blocks)


def _page_text(notion, page_id: str) -> str:
    """Flatten a page's block content to plain text."""
    parts: list[str] = []
    cursor = None
    while True:
        resp = notion.blocks.children.list(block_id=page_id, start_cursor=cursor)
        for block in resp["results"]:
            btype = block.get("type")
            data = block.get(btype, {})
            if "rich_text" in data:
                txt = _rich_text(data["rich_text"])
                if txt:
                    parts.append(txt)
        if not resp.get("has_more"):
            break
        cursor = resp.get("next_cursor")
    return "\n".join(parts)


def _page_title(page: dict) -> str:
    props = page.get("properties", {})
    for prop in props.values():
        if prop.get("type") == "title":
            return _rich_text(prop["title"]) or "Untitled"
    return "Untitled"


def ingest_notion(page_id: str | None = None,
                  department: str = "general") -> list[dict]:
    notion = _client()
    docs: list[dict] = []

    if page_id:
        pages = [{"id": page_id}]
    else:
        # Search every page shared with the integration
        results = notion.search(filter={"property": "object", "value": "page"})
        pages = results.get("results", [])

    for page in pages:
        pid = page["id"]
        try:
            full = notion.pages.retrieve(pid) if "properties" not in page else page
            title = _page_title(full)
            text = _page_text(notion, pid)
            if not text.strip():
                continue
            last_edited = full.get("last_edited_time", "")[:10]
            docs.append({
                "content": f"{title}\n\n{text}",
                "metadata": {
                    "source": title,
                    "platform": "notion",
                    "page": title,
                    "department": department,
                    "updated": last_edited or "Synced",
                },
            })
        except Exception as e:
            logger.error("Failed to read Notion page %s: %s", pid, e)

    logger.info("Ingested %d Notion page(s)", len(docs))
    return docs
