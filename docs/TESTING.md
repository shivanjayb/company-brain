# Testing Checklist

Every item below was executed against the running backend during the build.
Re-run them after install to verify your environment.

## Setup

```bash
cd backend && pip install -r requirements.txt && python -m scripts.seed
```

## Backend — endpoint tests

| # | Test | Expected | Verified |
|---|------|----------|----------|
| 1 | `GET /health` | 200, doc count, connector flags | ✅ |
| 2 | `POST /query` answerable ("sick leave policy") | 200, conf ≥ 80%, dept=hr, sources present | ✅ 92% |
| 3 | `POST /query` engineering ("deploy to production") | 200, dept=engineering, not a gap | ✅ 85% |
| 4 | `POST /query` validation (1-char question) | 422 rejected | ✅ |
| 5 | `POST /query` nonsense ("airspeed of a swallow") | 200, gap=true, conf≈0 | ✅ 0% gap |
| 6 | gap is logged to `/gaps` with counter | appears, count increments on repeat | ✅ |
| 7 | `POST /ingest/pdf` real PDF | 200, chunks_added ≥ 1 | ✅ |
| 8 | query the just-uploaded PDF | 200, PDF is top source | ✅ 100% |
| 9 | `POST /ingest/pdf` non-PDF file | 400 rejected | ✅ |
| 10 | `POST /ingest/notion` without key | 400 clean error (no crash) | ✅ |
| 11 | `POST /ingest/github` rate-limited | graceful empty result (no crash) | ✅ |
| 12 | `DELETE /gaps/{bad_id}` | 404 | ✅ |

## Pipeline / routing

| Query | Routed to | Confidence | Gap |
|-------|-----------|-----------|-----|
| sick leave policy | hr | 92% | no |
| deploy to production | engineering | 85% | no |
| why microservices | engineering | 100% | no |
| onboard engineers | hr | 100% | no |
| Q3 roadmap | product | 81% | no |
| airspeed of a swallow | — | 0% | **yes** |

## Edge cases covered

- Empty / too-short input → 422 (Pydantic validation)
- Missing API keys → 400 with actionable message, system stays up
- External API failure (GitHub 403 / rate limit) → logged, returns empty, no 500
- No documents match → knowledge gap, logged with frequency
- No `OPENAI_API_KEY` → local MiniLM embeddings + extractive answers (degraded, not broken)
- LangGraph import failure → sequential fallback orchestrator
- Duplicate gap queries → counter increments instead of duplicating rows

## Frontend — manual flow checks (demo mode)

- [ ] Landing → "Launch demo" navigates to the app shell
- [ ] Sidebar navigation switches all 5 pages
- [ ] Chat: suggestion chips send queries; answers show confidence bar + sources
- [ ] Chat: an unanswerable query shows the red gap banner and increments the sidebar gap badge
- [ ] Sources: PDF upload shows loading → success; doc count increments
- [ ] Sources: connect/disconnect toggles a platform's live status
- [ ] Gaps: severity filter works; "Add docs" / dismiss removes a row
- [ ] Settings: API-key show/hide toggle; save shows confirmation
- [ ] Responsive: usable down to mobile widths

## Live-backend smoke test (after wiring per FRONTEND_INTEGRATION.md)

```bash
# terminal 1
cd backend && uvicorn main:app --reload
# terminal 2
cd frontend && npm run dev
# then in the browser: ask a question, upload a PDF, watch a gap appear
```
