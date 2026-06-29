"""GitHub connector — pulls README + recent issues/PRs via the REST API."""
import base64
import logging

import requests

from config import settings

logger = logging.getLogger("company_brain.connector.github")
API = "https://api.github.com"


def _headers() -> dict:
    h = {"Accept": "application/vnd.github+json"}
    if settings.GITHUB_TOKEN:
        h["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    return h


def ingest_github(repo: str, department: str = "engineering",
                  max_issues: int = 20) -> list[dict]:
    """repo: 'owner/name'. Works on public repos without a token (rate-limited)."""
    docs: list[dict] = []
    headers = _headers()

    # 1) README
    try:
        r = requests.get(f"{API}/repos/{repo}/readme", headers=headers, timeout=15)
        if r.status_code == 200:
            content = base64.b64decode(r.json()["content"]).decode("utf-8", "ignore")
            docs.append({
                "content": content,
                "metadata": {
                    "source": f"{repo} README",
                    "platform": "github",
                    "page": "README.md",
                    "department": department,
                    "updated": "Synced",
                },
            })
        elif r.status_code == 404:
            logger.warning("No README found for %s", repo)
        else:
            r.raise_for_status()
    except requests.RequestException as e:
        logger.error("README fetch failed for %s: %s", repo, e)

    # 2) Recent issues + PRs (issues endpoint returns both)
    try:
        r = requests.get(
            f"{API}/repos/{repo}/issues",
            headers=headers,
            params={"state": "all", "per_page": max_issues},
            timeout=15,
        )
        if r.status_code == 200:
            for issue in r.json():
                body = (issue.get("body") or "").strip()
                if not body:
                    continue
                kind = "PR" if "pull_request" in issue else "Issue"
                docs.append({
                    "content": f"{kind}: {issue['title']}\n\n{body}",
                    "metadata": {
                        "source": f"{repo} #{issue['number']}",
                        "platform": "github",
                        "page": f"{kind} #{issue['number']}",
                        "department": department,
                        "updated": issue.get("updated_at", "")[:10] or "Synced",
                    },
                })
    except requests.RequestException as e:
        logger.error("Issue fetch failed for %s: %s", repo, e)

    logger.info("Ingested %d item(s) from GitHub repo %s", len(docs), repo)
    return docs
