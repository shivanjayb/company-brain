"""Slack connector — pulls channel history via the Slack Web API (bot token)."""
import logging

from config import settings

logger = logging.getLogger("company_brain.connector.slack")


def ingest_slack(channel_id: str, department: str = "general",
                 limit: int = 100) -> list[dict]:
    if not settings.SLACK_BOT_TOKEN:
        raise RuntimeError("SLACK_BOT_TOKEN not configured")

    from slack_sdk import WebClient
    from slack_sdk.errors import SlackApiError

    client = WebClient(token=settings.SLACK_BOT_TOKEN)
    docs: list[dict] = []

    try:
        info = client.conversations_info(channel=channel_id)
        channel_name = info["channel"]["name"]
    except SlackApiError as e:
        logger.error("Slack channel info failed: %s", e)
        channel_name = channel_id

    try:
        resp = client.conversations_history(channel=channel_id, limit=limit)
        messages = resp.get("messages", [])
        # Group messages into a single searchable document per channel
        texts = [m["text"] for m in messages if m.get("text") and not m.get("subtype")]
        if texts:
            joined = "\n".join(reversed(texts))   # chronological order
            docs.append({
                "content": f"#{channel_name} channel history:\n\n{joined}",
                "metadata": {
                    "source": f"#{channel_name}",
                    "platform": "slack",
                    "page": "Channel history",
                    "department": department,
                    "updated": "Synced",
                },
            })
    except SlackApiError as e:
        logger.error("Slack history fetch failed: %s", e)
        raise RuntimeError(f"Slack API error: {e.response['error']}")

    logger.info("Ingested %d message-block(s) from Slack #%s", len(docs), channel_name)
    return docs
