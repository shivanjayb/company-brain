# Company Brain

Company Brain gives teams a single place to ask questions about scattered internal knowledge. It brings GitHub, Notion, Slack and PDFs into a shared workspace and traces answers back to source material.

**[Open the website](https://company-brain-black.vercel.app)**

## How it works

The FastAPI backend ingests documents and extracts decisions, owners, deadlines and other entities. The LangGraph query pipeline classifies a question by department, retrieves relevant material, recalls prior decisions, and generates a cited answer with a confidence score. Low-coverage questions feed a knowledge-gap view. The workflow pipeline can summarize documents and record follow-up actions.

The React dashboard surfaces answers, ingestion status, gaps, decision history and workflow events. Bundled sample data lets you explore the workflow before connecting external accounts. See the [demo walkthrough](docs/DEMO_SCRIPT.md).

## Quick start (only a Gemini key needed)

```bash
# 1. Configure
cp .env.example .env        # paste your GEMINI_API_KEY

# 2. Backend
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python run.py     # -> http://localhost:8000

# 3. Frontend (new terminal)
cd frontend
npm install && npm run dev  # -> http://localhost:5173
```

Then open http://localhost:5173, go to **Sources → Sync now**. This ingests the bundled
fictional-company docs (Nimbus Labs) + sample PDFs — no external accounts required.
The first sync downloads a small local embedding model (~80 MB) and runs one extraction
LLM call per document, so give it a couple of minutes.

Try on the **Ask** page:
- *"What's the leave policy?"* → routed to HR, cited, high confidence
- *"Why does our public API use REST instead of GraphQL?"* → Engineering + decision memory with rejected alternatives
- *"What is the meal expense limit when travelling?"* → conflicting sources: answer prefers the newer doc and flags the outdated 2025 PDF
- *"What is the parental leave policy for contractors?"* → documented nowhere → logged on the **Knowledge Gaps** dashboard

## Connecting real platforms

All optional — add tokens to `.env` and hit **Sync now** again.

| Platform | Setup |
|---|---|
| **GitHub** | Fine-grained PAT (Contents/Issues/PRs read) → `GITHUB_TOKEN`, `GITHUB_REPOS=owner/repo`. Seed a demo repo with `seed_data/seeding/seed_github.py`. |
| **Notion** | Internal integration token → `NOTION_TOKEN`; share pages with the integration. Seed a demo wiki with `seed_data/seeding/seed_notion.py <parent_page_id>`. |
| **Slack** | Bot token (`channels:read`, `channels:history`, `chat:write`) → `SLACK_BOT_TOKEN`; invite the bot to channels. Or just `SLACK_WEBHOOK_URL` for outgoing notifications. Without either, notifications are recorded as *simulated* so the demo still works. |
| **PDFs** | Upload from the Sources page — triggers the full autonomous workflow (summary → action items → notification). |

## Regenerating sample PDFs

```bash
backend/.venv/bin/python scripts/make_sample_pdfs.py
```

## API surface

`POST /api/query` · `POST /api/ingest/sync` · `POST /api/ingest/upload` ·
`GET /api/gaps` · `GET /api/decisions/graph` · `GET /api/sources` ·
`GET /api/workflows/events` · `POST /api/workflows/scan-deadlines` · `GET /api/stats`

Interactive docs at http://localhost:8000/docs once the backend is running.
