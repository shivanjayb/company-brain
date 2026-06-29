# API Reference

Base URL: `http://localhost:8000` · Interactive docs: `http://localhost:8000/docs`

All request/response bodies are JSON unless noted. Errors return
`{ "detail": "<message>" }` with an appropriate 4xx/5xx status.

---

## `GET /health`

Service + connector status.

```bash
curl http://localhost:8000/health
```
```json
{
  "status": "ok",
  "total_documents": 6,
  "llm_enabled": true,
  "embedding_mode": "openai",
  "connectors": { "pdf": true, "notion": true, "github": true, "slack": false }
}
```

---

## `POST /query`

Ask a question. Runs the full agent graph.

| Field | Type | Required | Notes |
|-------|------|----------|-------|
| `question` | string | yes | 2–2000 chars |
| `department` | string | no | force a department; omit to auto-route |

```bash
curl -X POST http://localhost:8000/query \
  -H "Content-Type: application/json" \
  -d '{"question": "What is our sick leave policy?"}'
```
```json
{
  "answer": "Employees receive 12 days of paid sick leave per year...",
  "confidence": 92,
  "department": "hr",
  "sources": [
    { "name": "Employee Handbook 2024", "platform": "notion",
      "page": "HR > Leave Policy", "updated": "Mar 2024" }
  ],
  "is_knowledge_gap": false
}
```

A knowledge gap returns `is_knowledge_gap: true`, low confidence, and is logged
to `/gaps` automatically.

---

## `POST /ingest/pdf`

Upload and index a PDF (multipart form).

| Field | Type | Notes |
|-------|------|-------|
| `file` | file | must be `.pdf` |
| `department` | query/form | optional, defaults to `general` |

```bash
curl -X POST "http://localhost:8000/ingest/pdf?department=finance" \
  -F "file=@policy.pdf"
```
```json
{ "status": "ok", "source": "policy.pdf", "chunks_added": 4,
  "message": "Indexed 4 chunk(s) from 1 document(s)." }
```

---

## `POST /ingest/notion`

Index Notion pages shared with your integration.

| Field | Type | Notes |
|-------|------|-------|
| `page_id` | string | optional — omit to index all shared pages |

```bash
curl -X POST http://localhost:8000/ingest/notion \
  -H "Content-Type: application/json" -d '{}'
```
Requires `NOTION_API_KEY`. Returns `400` with a clear message if unset.

---

## `POST /ingest/github`

Index a repo's README + recent issues/PRs.

```bash
curl -X POST http://localhost:8000/ingest/github \
  -H "Content-Type: application/json" -d '{"repo": "owner/name"}'
```
Works on public repos without a token (rate-limited). `GITHUB_TOKEN` raises
limits and enables private repos.

---

## `POST /ingest/slack`

Index a channel's recent history.

```bash
curl -X POST http://localhost:8000/ingest/slack \
  -H "Content-Type: application/json" -d '{"channel_id": "C0123456789"}'
```
Requires `SLACK_BOT_TOKEN` with `channels:history` + `channels:read`.

---

## `GET /gaps`

List knowledge gaps, most-asked first.

```bash
curl http://localhost:8000/gaps
```
```json
{
  "gaps": [
    { "id": 1, "query": "Q3 marketing budget", "count": 7,
      "department": "Finance", "date": "Jun 15", "severity": "high" }
  ],
  "total": 1,
  "total_failed_queries": 7
}
```

Severity is derived from frequency: `≥5 high`, `≥3 med`, else `low`.

---

## `DELETE /gaps/{id}`

Resolve/dismiss a gap (e.g. after documenting the topic).

```bash
curl -X DELETE http://localhost:8000/gaps/1
```
```json
{ "status": "deleted", "id": 1 }
```
Returns `404` if the id doesn't exist.
