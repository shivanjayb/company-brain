"""Extraction Agent.

One structured LLM pass per document that returns everything the rest of the
system needs: department, summary, decisions (what/when/who/why/rejected),
action items and deadlines.
"""
from ..config import DEPARTMENTS, FAST_MODEL
from ..llm import complete_json

_SCHEMA = {
    "type": "object",
    "properties": {
        "department": {"type": "string", "enum": DEPARTMENTS},
        "summary": {"type": "string"},
        "decisions": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "what": {"type": "string"},
                    "when": {"type": "string"},
                    "who": {"type": "string"},
                    "why": {"type": "string"},
                    "rejected_alternatives": {"type": "array", "items": {"type": "string"}},
                    "tags": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["what", "when", "who", "why", "rejected_alternatives", "tags"],
                "additionalProperties": False,
            },
        },
        "action_items": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "description": {"type": "string"},
                    "owner": {"type": "string"},
                    "deadline": {"type": "string"},
                },
                "required": ["description", "owner", "deadline"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["department", "summary", "decisions", "action_items"],
    "additionalProperties": False,
}

_SYSTEM = """You are the Extraction Agent of Company Brain, an organizational \
intelligence system. You read one internal company document and extract structured \
organizational knowledge from it.

Rules:
- department: classify the document into exactly one of HR, Engineering, Finance, \
Product, or General (cross-cutting / company-wide).
- summary: 2-3 sentences, written for an employee who has never seen the document.
- decisions: only REAL organizational decisions that were made (technology choices, \
policy changes, pricing calls...). For each, capture what was decided, when, by whom, \
why, and which alternatives were considered and rejected. Use "" for unknown fields \
and [] when no alternatives are mentioned. tags: 2-4 short lowercase topic tags \
(e.g. "api", "pricing", "leave-policy") used to link related decisions.
- action_items: concrete tasks with an owner and/or deadline if stated; use "" for \
unknown owner/deadline. Do not invent tasks.
- If the document contains no decisions or action items, return empty lists."""


def extract(title: str, source: str, text: str) -> dict:
    user = f"Document title: {title}\nSource system: {source}\n\n---\n{text[:24000]}\n---"
    return complete_json(FAST_MODEL, _SYSTEM, user, _SCHEMA, max_tokens=3000)
