"""Workflow Agent — a LangGraph pipeline for autonomous actions.

On every newly ingested document:  summarize -> extract action items -> notify.
On demand:                          scan for approaching deadlines without owners
                                    and escalate them.

Notifications go to Slack when a bot token / webhook is configured; otherwise
they are recorded as simulated notifications so the demo works with zero creds.
"""
from typing import TypedDict

import requests
from langgraph.graph import END, START, StateGraph

from .. import db
from ..config import SLACK_BOT_TOKEN, SLACK_NOTIFY_CHANNEL, SLACK_WEBHOOK_URL


class WorkflowState(TypedDict, total=False):
    doc_id: str
    title: str
    department: str
    summary: str
    action_items: list
    notification: dict


def record_summary(state: WorkflowState) -> WorkflowState:
    db.log_event("summary", {
        "doc_id": state["doc_id"],
        "title": state["title"],
        "department": state.get("department"),
        "summary": state.get("summary", ""),
    })
    return {}


def record_action_items(state: WorkflowState) -> WorkflowState:
    for item in state.get("action_items", []):
        db.save_action_item(
            state["doc_id"],
            item.get("description", ""),
            item.get("owner", ""),
            item.get("deadline", ""),
        )
    return {}


def notify(state: WorkflowState) -> WorkflowState:
    n_items = len(state.get("action_items", []))
    text = (
        f":brain: *Company Brain* ingested *{state['title']}* "
        f"({state.get('department', 'General')}).\n"
        f"> {state.get('summary', '')}\n"
        f"Action items extracted: {n_items}"
    )
    result = send_slack(text)
    db.log_event("notification", {
        "doc_id": state["doc_id"],
        "title": state["title"],
        "channel": SLACK_NOTIFY_CHANNEL,
        "delivered": result["delivered"],
        "via": result["via"],
        "text": text,
    })
    return {"notification": result}


def send_slack(text: str) -> dict:
    """Post to Slack via bot token or webhook; fall back to a simulated send."""
    try:
        if SLACK_BOT_TOKEN:
            r = requests.post(
                "https://slack.com/api/chat.postMessage",
                headers={"Authorization": f"Bearer {SLACK_BOT_TOKEN}"},
                json={"channel": SLACK_NOTIFY_CHANNEL, "text": text},
                timeout=15,
            )
            ok = r.ok and r.json().get("ok", False)
            return {"delivered": ok, "via": "slack_bot"}
        if SLACK_WEBHOOK_URL:
            r = requests.post(SLACK_WEBHOOK_URL, json={"text": text}, timeout=15)
            return {"delivered": r.ok, "via": "slack_webhook"}
    except requests.RequestException:
        pass
    return {"delivered": False, "via": "simulated"}


def build_workflow_graph():
    g = StateGraph(WorkflowState)
    g.add_node("record_summary", record_summary)
    g.add_node("record_action_items", record_action_items)
    g.add_node("notify", notify)
    g.add_edge(START, "record_summary")
    g.add_edge("record_summary", "record_action_items")
    g.add_edge("record_action_items", "notify")
    g.add_edge("notify", END)
    return g.compile()


_graph = None


def run_document_workflow(doc_id, title, department, summary, action_items) -> dict:
    global _graph
    if _graph is None:
        _graph = build_workflow_graph()
    result = _graph.invoke({
        "doc_id": doc_id,
        "title": title,
        "department": department,
        "summary": summary,
        "action_items": action_items,
    })
    return result.get("notification", {})


def escalate_ownerless_deadlines() -> list[dict]:
    """Find open action items that have a deadline but no owner and escalate them."""
    escalated = []
    for item in db.list_action_items():
        if item["status"] == "open" and item["deadline"] and not item["owner"]:
            text = (
                f":rotating_light: *Deadline without an owner*: "
                f"“{item['description']}” is due {item['deadline']} "
                f"and nobody owns it."
            )
            result = send_slack(text)
            db.log_event("escalation", {
                "action_item_id": item["id"],
                "description": item["description"],
                "deadline": item["deadline"],
                "delivered": result["delivered"],
                "via": result["via"],
            })
            escalated.append(item)
    return escalated
