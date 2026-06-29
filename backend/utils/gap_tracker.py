"""JSON-backed knowledge-gap log. Tracks unanswerable queries + frequency."""
import json
import logging
import os
from datetime import datetime
from threading import Lock

from config import settings

logger = logging.getLogger("company_brain.gaps")
_lock = Lock()


def _severity(count: int) -> str:
    if count >= 5:
        return "high"
    if count >= 3:
        return "med"
    return "low"


def _load_raw() -> list:
    if not os.path.exists(settings.GAPS_FILE):
        return []
    try:
        with open(settings.GAPS_FILE) as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError) as e:
        logger.error("Could not read gaps file: %s", e)
        return []


def _save_raw(gaps: list) -> None:
    os.makedirs(os.path.dirname(settings.GAPS_FILE), exist_ok=True)
    with open(settings.GAPS_FILE, "w") as f:
        json.dump(gaps, f, indent=2)


def log_gap(query: str, department: str = "General") -> None:
    """Record a failed query, incrementing its counter if already seen."""
    with _lock:
        gaps = _load_raw()
        q = query.strip().lower()
        for g in gaps:
            if g["query"].strip().lower() == q:
                g["count"] += 1
                _save_raw(gaps)
                logger.info("Gap incremented (%dx): %s", g["count"], query)
                return
        new_id = max([g["id"] for g in gaps], default=0) + 1
        gaps.append({
            "id": new_id,
            "query": query.strip(),
            "count": 1,
            "department": department,
            "date": datetime.now().strftime("%b %d"),
        })
        _save_raw(gaps)
        logger.info("New knowledge gap logged: %s", query)


def list_gaps() -> list:
    """Return all gaps with severity recomputed, most-asked first."""
    gaps = _load_raw()
    for g in gaps:
        g["severity"] = _severity(g["count"])
    return sorted(gaps, key=lambda g: g["count"], reverse=True)


def delete_gap(gap_id: int) -> bool:
    with _lock:
        gaps = _load_raw()
        new = [g for g in gaps if g["id"] != gap_id]
        if len(new) == len(gaps):
            return False
        _save_raw(new)
        return True
