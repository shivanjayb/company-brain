"""Seed a GitHub demo repo with a README, issues, and decision-rich discussion.

Setup:
 1. Create a repo (e.g. nimbus-labs/platform or under your own account).
 2. Put a PAT with Contents+Issues write access in .env as GITHUB_TOKEN.
 3. Run: backend/.venv/bin/python seed_data/seeding/seed_github.py <owner/repo>

Then set GITHUB_REPOS=<owner/repo> in .env and hit "Sync now" in the app.
"""
import base64
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "backend"))
from app.config import GITHUB_TOKEN  # noqa: E402

API = "https://api.github.com"
HEADERS = {"Authorization": f"Bearer {GITHUB_TOKEN}",
           "Accept": "application/vnd.github+json"}

README = """# Nimbus Labs Platform

Core services for the Nimbus Labs workflow automation platform.

## Services
- `api-gateway` — public REST API v2 (Go). REST was chosen over GraphQL in ADR-014
  (March 2026): better OpenAPI/SDK tooling for enterprise customers, simpler
  per-resource rate limiting, and CDN caching cut p95 latency 41% in the prototype.
- `core` — domain services, gRPC internally (ADR-009).
- `ingest` — Kafka pipeline into ClickHouse.

## Development
- Go 1.22+, `make dev` boots the local stack via docker compose.
- Every merge to `main` auto-deploys to staging. Production deploys are
  Tuesday–Thursday only (post-incident decision, Feb 2026).

## Milestone: hybrid-pricing
Billing engine changes for the July 2026 hybrid seat+usage pricing model.
"""

ISSUES = [
    ("Implement tiered ClickHouse retention",
     "Cloud costs ran 14% over budget in March 2026 due to ClickHouse storage growth. "
     "Implement 90-day hot / S3 cold tiering. **Due May 31, 2026.** No owner assigned yet."),
    ("Audit log API design",
     "Most-requested enterprise feature (34 customer requests, Q1 2026 research). "
     "Draft the OpenAPI spec for `/v2/audit-events` and circulate for review."),
    ("Workflow builder error messages rewrite",
     "27% of negative survey comments in Q1 2026 research were about error messages. "
     "Rewrite scoped into Workflows v2, due June 15, 2026. Owner: web team."),
]


def main(repo: str):
    # README (create or update)
    existing = requests.get(f"{API}/repos/{repo}/contents/README.md", headers=HEADERS, timeout=20)
    payload = {"message": "docs: seed README",
               "content": base64.b64encode(README.encode()).decode()}
    if existing.ok:
        payload["sha"] = existing.json()["sha"]
    r = requests.put(f"{API}/repos/{repo}/contents/README.md",
                     headers=HEADERS, json=payload, timeout=20)
    print("README ->", r.status_code)

    for title, body in ISSUES:
        r = requests.post(f"{API}/repos/{repo}/issues", headers=HEADERS,
                          json={"title": title, "body": body}, timeout=20)
        print("issue:", title, "->", r.status_code)


if __name__ == "__main__":
    if not GITHUB_TOKEN:
        sys.exit("Set GITHUB_TOKEN in .env first")
    if len(sys.argv) != 2:
        sys.exit("Usage: python seed_github.py <owner/repo>")
    main(sys.argv[1])
