"""GitHub connector: READMEs, PRs (with discussion), issues, recent commits.

Uses the REST API with a personal access token. Configure GITHUB_TOKEN and
GITHUB_REPOS (comma-separated owner/repo) in .env.
"""
import base64

import requests

from ..config import GITHUB_REPOS, GITHUB_TOKEN

API = "https://api.github.com"


def _headers():
    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }


def _get(path, params=None):
    r = requests.get(f"{API}{path}", headers=_headers(), params=params or {}, timeout=20)
    if r.status_code == 404:
        return None
    r.raise_for_status()
    return r.json()


def configured() -> bool:
    return bool(GITHUB_TOKEN and GITHUB_REPOS)


def fetch() -> list[dict]:
    docs = []
    if not configured():
        return docs
    for repo in GITHUB_REPOS:
        docs.extend(_fetch_repo(repo))
    return docs


def _fetch_repo(repo: str) -> list[dict]:
    docs = []

    readme = _get(f"/repos/{repo}/readme")
    if readme:
        text = base64.b64decode(readme["content"]).decode("utf-8", errors="replace")
        docs.append({
            "doc_id": f"github:{repo}:readme",
            "title": f"{repo} README",
            "source": "github",
            "url": readme.get("html_url"),
            "updated": None,
            "text": text,
            "department": "Engineering",
        })

    for pr in (_get(f"/repos/{repo}/pulls", {"state": "all", "per_page": 20}) or []):
        body = pr.get("body") or ""
        comments = _get(pr["comments_url"].replace(API, "")) or []
        discussion = "\n".join(
            f"{c['user']['login']}: {c.get('body', '')}" for c in comments[:20])
        docs.append({
            "doc_id": f"github:{repo}:pr:{pr['number']}",
            "title": f"PR #{pr['number']}: {pr['title']}",
            "source": "github",
            "url": pr["html_url"],
            "updated": (pr.get("updated_at") or "")[:10] or None,
            "text": f"Pull request by {pr['user']['login']} ({pr['state']}).\n\n"
                    f"{body}\n\nDiscussion:\n{discussion}",
            "department": "Engineering",
        })

    for issue in (_get(f"/repos/{repo}/issues", {"state": "all", "per_page": 20}) or []):
        if "pull_request" in issue:
            continue  # the issues endpoint also returns PRs
        docs.append({
            "doc_id": f"github:{repo}:issue:{issue['number']}",
            "title": f"Issue #{issue['number']}: {issue['title']}",
            "source": "github",
            "url": issue["html_url"],
            "updated": (issue.get("updated_at") or "")[:10] or None,
            "text": issue.get("body") or "(no description)",
            "department": "Engineering",
        })

    commits = _get(f"/repos/{repo}/commits", {"per_page": 30}) or []
    if commits:
        log = "\n".join(
            f"- {c['sha'][:7]} {c['commit']['message'].splitlines()[0]} "
            f"({c['commit']['author']['name']})"
            for c in commits
        )
        docs.append({
            "doc_id": f"github:{repo}:commits",
            "title": f"{repo} recent commit history",
            "source": "github",
            "url": f"https://github.com/{repo}/commits",
            "updated": (commits[0]["commit"]["author"]["date"] or "")[:10] or None,
            "text": f"Recent commits on {repo}:\n{log}",
            "department": "Engineering",
        })
    return docs
