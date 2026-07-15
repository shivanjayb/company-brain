"""Slack connector: ingests recent channel history as daily digests.

Requires a bot token with channels:read + channels:history, and the bot must
be invited to the channels you want indexed.
"""
from collections import defaultdict
from datetime import datetime, timezone

import requests

from ..config import SLACK_BOT_TOKEN

API = "https://slack.com/api"


def _get(method, params=None):
    r = requests.get(
        f"{API}/{method}",
        headers={"Authorization": f"Bearer {SLACK_BOT_TOKEN}"},
        params=params or {},
        timeout=20,
    )
    r.raise_for_status()
    data = r.json()
    if not data.get("ok"):
        return None
    return data


def configured() -> bool:
    return bool(SLACK_BOT_TOKEN)


def fetch() -> list[dict]:
    docs = []
    if not configured():
        return docs
    channels = (_get("conversations.list", {"types": "public_channel", "limit": 100})
                or {}).get("channels", [])
    users = {u["id"]: u.get("real_name") or u.get("name", "unknown")
             for u in (_get("users.list") or {}).get("members", [])}

    for ch in channels:
        if not ch.get("is_member"):
            continue
        history = _get("conversations.history", {"channel": ch["id"], "limit": 200})
        if not history:
            continue
        by_day = defaultdict(list)
        for msg in reversed(history.get("messages", [])):
            if msg.get("subtype"):
                continue
            ts = datetime.fromtimestamp(float(msg["ts"]), tz=timezone.utc)
            author = users.get(msg.get("user", ""), "unknown")
            by_day[ts.date().isoformat()].append(f"{author}: {msg.get('text', '')}")
        for day, lines in by_day.items():
            docs.append({
                "doc_id": f"slack:{ch['name']}:{day}",
                "title": f"#{ch['name']} — {day}",
                "source": "slack",
                "url": None,
                "updated": day,
                "text": "\n".join(lines),
                "department": None,
            })
    return docs
