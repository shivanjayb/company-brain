"""Gemini client helpers shared by all agents.

Two entry points (same signatures the whole app depends on):
  - complete_text(...)  -> plain text answer
  - complete_json(...)  -> JSON-constrained answer, parsed into a dict

Uses Google's `google-genai` SDK (`pip install google-genai`).

Gemini 2.5+ gotcha this file works around: those models "think" before
answering, and thinking tokens count against max_output_tokens. With a small
budget the model can spend everything thinking and return ZERO visible text —
which used to surface as silent empty answers. We now (a) try to disable
thinking, (b) give generous output budgets, and (c) raise a loud error instead
of returning empty text.
"""
import json
import re
import time

from google import genai
from google.genai import types

from .config import GEMINI_API_KEY

_client = None

# Gemini's free tier frequently returns transient 503/504/429 under load.
# Retry those a few times with backoff before giving up.
_RETRY_STATUSES = ("429", "500", "502", "503", "504",
                   "resource_exhausted", "deadline_exceeded", "unavailable")
_MAX_RETRIES = 4

# Some models (e.g. 2.5-flash) allow disabling thinking entirely; others
# (e.g. 2.5-pro) reject thinking_budget=0. We try once per process and
# remember the outcome.
_supports_no_thinking: dict[str, bool] = {}


def client() -> "genai.Client":
    global _client
    if _client is None:
        # Cap request time so a slow call fails instead of hanging forever.
        _client = genai.Client(
            api_key=GEMINI_API_KEY or None,
            http_options=types.HttpOptions(timeout=90_000),  # milliseconds
        )
    return _client


def _is_transient(err: Exception) -> bool:
    msg = str(err).lower()
    return any(s in msg for s in _RETRY_STATUSES)


def _call_once(model, contents, config_kwargs):
    """One generate_content call; disables thinking when the model allows it."""
    if _supports_no_thinking.get(model, True):
        try:
            return client().models.generate_content(
                model=model,
                contents=contents,
                config=types.GenerateContentConfig(
                    **config_kwargs,
                    thinking_config=types.ThinkingConfig(thinking_budget=0),
                ),
            )
        except Exception as e:  # noqa: BLE001
            msg = str(e).lower()
            if "thinking" in msg or "budget" in msg:
                _supports_no_thinking[model] = False  # model insists on thinking
            else:
                raise
    return client().models.generate_content(
        model=model,
        contents=contents,
        config=types.GenerateContentConfig(**config_kwargs),
    )


def _generate_text(model, contents, config_kwargs) -> str:
    """Call Gemini with retry on transient errors; never return silent-empty."""
    last = None
    for attempt in range(_MAX_RETRIES):
        try:
            resp = _call_once(model, contents, config_kwargs)
            text = (resp.text or "").strip()
            if text:
                return text
            # Empty text: figure out why and say so instead of failing silently.
            reason = "unknown"
            if getattr(resp, "candidates", None):
                reason = str(getattr(resp.candidates[0], "finish_reason", "unknown"))
            elif getattr(resp, "prompt_feedback", None):
                reason = f"prompt blocked: {resp.prompt_feedback}"
            raise RuntimeError(
                f"Gemini returned an empty response (finish_reason={reason}). "
                "If this says MAX_TOKENS, the model spent its whole output budget "
                "on internal thinking — try a different model in .env "
                "(run scripts/list_gemini_models.py to see options)."
            )
        except Exception as e:  # noqa: BLE001 - re-raised after retries
            last = e
            if not _is_transient(e) or attempt == _MAX_RETRIES - 1:
                raise
            time.sleep(2 ** attempt)  # 1s, 2s, 4s, 8s
    raise last


def _strip_fences(text: str) -> str:
    """Gemini sometimes wraps JSON in ```json ... ``` even when asked not to."""
    text = text.strip()
    match = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    return match.group(1) if match else text


def complete_text(model: str, system: str, user: str, max_tokens: int = 4096) -> str:
    return _generate_text(model, user, {
        "system_instruction": system,
        # Generous headroom: on models where thinking can't be disabled,
        # thinking tokens eat into this budget.
        "max_output_tokens": max(max_tokens, 4096),
    })


def complete_json(model: str, system: str, user: str, schema: dict, max_tokens: int = 4096) -> dict:
    schema_instruction = (
        f"{system}\n\n"
        "You MUST respond with ONLY a single valid JSON object matching this JSON Schema. "
        "No markdown code fences, no commentary, no text before or after the JSON.\n\n"
        f"JSON Schema:\n{json.dumps(schema)}"
    )
    raw = _generate_text(model, user, {
        "system_instruction": schema_instruction,
        "max_output_tokens": max(max_tokens, 4096),
        "response_mime_type": "application/json",
    })
    raw = _strip_fences(raw)
    try:
        return json.loads(raw)
    except json.JSONDecodeError:
        # Last-resort recovery: grab the largest {...} span in the response.
        match = re.search(r"\{.*\}", raw, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise RuntimeError(
            f"Gemini returned invalid JSON (first 200 chars): {raw[:200]}"
        )
