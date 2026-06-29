"""Query Agent — generates a grounded answer + calibrated confidence.

Confidence is driven by the *best* matching chunk (not the average, which
dilutes a strong top hit with the irrelevant tail) and is calibrated per
embedding model, since local MiniLM cosine scores run lower than OpenAI's.
"""
import logging

from config import settings
from vector.store import store

logger = logging.getLogger("company_brain.query")

try:
    from openai import OpenAI
    _client = OpenAI(api_key=settings.OPENAI_API_KEY) if settings.OPENAI_API_KEY else None
except Exception as e:
    logger.warning("OpenAI client unavailable: %s", e)
    _client = None

SYSTEM_PROMPT = (
    "You are Company Brain, an internal knowledge assistant. "
    "Answer the question using ONLY the numbered context passages provided. "
    "Be concise, specific, and factual. If the context does not contain the "
    "answer, reply exactly: 'I don't have documentation on this topic.' "
    "Never invent policies, numbers, or names that aren't in the context."
)

# Similarity → confidence calibration: (sim at 0%, sim at 100%).
# Local MiniLM tops out ~0.6 for excellent matches; OpenAI runs higher.
_CALIBRATION = {
    "openai": (0.15, 0.85),
    "local-minilm": (0.20, 0.62),
}

_REFUSAL = "i don't have documentation"


def _top_similarity(chunks: list[dict]) -> float:
    return max(0.0, min(1.0, 1.0 - chunks[0]["distance"]))


def _confidence(chunks: list[dict]) -> int:
    """Calibrated confidence from the best-matching chunk, plus a small
    bonus when a second chunk also matches well (corroboration)."""
    if not chunks:
        return 0
    lo, hi = _CALIBRATION.get(store.embedding_mode, (0.15, 0.85))
    top = _top_similarity(chunks)
    base = (top - lo) / (hi - lo)
    if len(chunks) > 1:
        second = max(0.0, 1.0 - chunks[1]["distance"])
        base += 0.08 * max(0.0, (second - lo) / (hi - lo))
    return round(max(0.0, min(1.0, base)) * 100)


def _sources(chunks: list[dict]) -> list[dict]:
    seen, out = set(), []
    for c in chunks:
        m = c["metadata"]
        key = (m.get("source"), m.get("page"))
        if key in seen:
            continue
        seen.add(key)
        out.append({
            "name": m.get("source", "Unknown"),
            "platform": m.get("platform", "unknown"),
            "page": m.get("page", ""),
            "updated": m.get("updated", ""),
        })
    return out


def _extractive_fallback(chunks: list[dict]) -> str:
    return ("(No LLM key configured — returning the most relevant indexed passage)\n\n"
            + chunks[0]["content"])


def query_node(state: dict) -> dict:
    chunks = state.get("retrieved", [])

    if not chunks:
        return {
            "answer": "No documentation found for this topic across any connected "
                      "source. This has been flagged as a knowledge gap.",
            "confidence": 0, "sources": [], "is_gap": True,
        }

    confidence = _confidence(chunks)
    context = "\n\n".join(f"[{i + 1}] {c['content']}" for i, c in enumerate(chunks))
    llm_refused = False

    if _client:
        try:
            resp = _client.chat.completions.create(
                model=settings.LLM_MODEL,
                temperature=0.1,
                messages=[
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {"role": "user",
                     "content": f"Context:\n{context}\n\nQuestion: {state['query']}"},
                ],
            )
            answer = resp.choices[0].message.content.strip()
            llm_refused = _REFUSAL in answer.lower()
        except Exception as e:
            logger.error("LLM call failed, using extractive fallback: %s", e)
            answer = _extractive_fallback(chunks)
    else:
        answer = _extractive_fallback(chunks)

    # Gap if: weak retrieval, or the LLM explicitly couldn't answer from context.
    is_gap = confidence < settings.GAP_THRESHOLD or llm_refused
    if is_gap:
        confidence = min(confidence, 18)        # keep UI coherent with the gap banner

    return {
        "answer": answer,
        "confidence": confidence,
        "sources": _sources(chunks),
        "is_gap": is_gap,
    }
