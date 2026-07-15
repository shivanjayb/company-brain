"""List every Gemini model your API key can actually use.

Run this from the backend venv after setting GEMINI_API_KEY in .env:
    backend/.venv/bin/python scripts/list_gemini_models.py

It prints every model that supports generateContent (i.e. can be used for
chat/completion) — pick one of these for ANSWER_MODEL / FAST_MODEL in .env.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.config import GEMINI_API_KEY  # noqa: E402

if not GEMINI_API_KEY:
    sys.exit("GEMINI_API_KEY is not set in .env — set it first.")

from google import genai  # noqa: E402

client = genai.Client(api_key=GEMINI_API_KEY)

print("Models available to your key that support generateContent:\n")
found = False
for m in client.models.list():
    actions = getattr(m, "supported_actions", None) or []
    if "generateContent" in actions:
        found = True
        name = m.name.replace("models/", "")
        print(f"  {name}")

if not found:
    print("  (none found — check that your key is valid and has the Generative Language API enabled)")

print("\nCopy one of the names above into .env as ANSWER_MODEL and FAST_MODEL.")
