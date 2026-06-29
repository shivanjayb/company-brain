# Company Brain

> AI-powered organisational knowledge agent — built for the Nexus Hackathon.

Ask anything about your company and get a **cited answer with a confidence
score**. Connect Notion, GitHub, Slack, and PDFs. When the system can't answer,
it logs the question as a **knowledge gap** so you can see what your company
hasn't documented.

---

## The three differentiators

| # | Feature | What it does |
|---|---------|--------------|
| 1 | **Department routing** | A keyword router sends each query to the right department's context (HR / Engineering / Finance / Product) instead of brute-forcing the whole corpus. |
| 2 | **Confidence scoring** | Every answer carries a calibrated confidence % plus the exact source, page, and last-updated date — so you know whether to trust it. |
| 3 | **Knowledge gap detection** | Unanswerable queries are logged with a frequency counter, turning "we don't know" into a prioritised, exportable list. |

---

## Architecture

```
                    ┌──────────── FastAPI backend ────────────┐
  React frontend    │                                          │
  (Vite)  ───────►  │   /query   →   LangGraph agent graph      │
                    │                 ├─ Retrieval Agent        │
                    │                 │    ├─ Department Router  │
                    │                 │    └─ ChromaDB (vectors) │
                    │                 └─ Query Agent             │
                    │                      ├─ GPT-4o-mini        │
                    │                      └─ Confidence + Gap   │
                    │                                            │
  Connectors  ───►  │   /ingest/{pdf,notion,github,slack}        │
  (PDF/Notion/      │      → chunk → embed → ChromaDB            │
   GitHub/Slack)    │                                            │
                    │   /gaps   →   JSON-backed gap tracker      │
                    └──────────────────────────────────────────┘
```

**Pipeline:** `source → connector → chunk (500-tok) → embed → ChromaDB → route → retrieve top-5 → LLM → answer + confidence + source`

Full detail in [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Quickstart

### 1. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                    # optional — add your keys
python -m scripts.seed                                  # load sample company docs
uvicorn main:app --reload                               # → http://localhost:8000
```

Open **http://localhost:8000/docs** for interactive Swagger API docs.

> **No API keys?** It still runs. Without `OPENAI_API_KEY` the system uses local
> MiniLM embeddings and returns the most relevant indexed passage instead of an
> LLM-generated answer. Add the key for full generative answers and sharp gap
> detection.

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env                                    # point VITE_API_URL at the backend
npm run dev                                              # → http://localhost:5173
```

The shipped `App.jsx` runs in **demo mode** (self-contained, no backend needed —
perfect for a guaranteed-working demo). To wire it to the live backend, follow
[`docs/FRONTEND_INTEGRATION.md`](docs/FRONTEND_INTEGRATION.md) — it's a small,
well-marked set of swaps using the included `api.js` client.

---

## Project structure

```
company-brain/
├── README.md
├── backend/
│   ├── main.py                 FastAPI app — routes, CORS, logging, errors
│   ├── config.py               env-driven settings (pydantic-settings)
│   ├── schemas.py              request/response models (validation)
│   ├── requirements.txt
│   ├── .env.example
│   ├── connectors/             real integrations, one file each
│   │   ├── pdf_connector.py        PyMuPDF (no API)
│   │   ├── notion_connector.py     official Notion API
│   │   ├── github_connector.py     GitHub REST API
│   │   └── slack_connector.py      Slack Web API
│   ├── agents/
│   │   ├── state.py            shared AgentState (TypedDict)
│   │   ├── router.py           department keyword router
│   │   ├── retrieval_agent.py  dept detect + vector search
│   │   ├── query_agent.py      LLM answer + calibrated confidence
│   │   └── graph.py            LangGraph wiring (+ sequential fallback)
│   ├── vector/
│   │   ├── chunker.py          RecursiveCharacterTextSplitter
│   │   └── store.py            ChromaDB + embeddings
│   ├── utils/
│   │   ├── logger.py
│   │   └── gap_tracker.py      JSON gap log w/ frequency + severity
│   └── scripts/
│       └── seed.py             load sample docs through the real pipeline
├── frontend/
│   ├── App.jsx                 full UI (5 pages) — demo mode out of the box
│   ├── api.js                  real backend client
│   ├── main.jsx / index.html   Vite entry
│   └── package.json
└── docs/
    ├── API.md                  endpoint reference + curl examples
    ├── ARCHITECTURE.md         pipeline, agent graph, data model, decisions
    ├── TESTING.md              test checklist + verified results
    └── FRONTEND_INTEGRATION.md wiring the UI to the live API
```

---

## Tech stack

**Backend:** FastAPI · LangGraph · ChromaDB · OpenAI (`text-embedding-3-small` +
`gpt-4o-mini`) · PyMuPDF · notion-client · slack_sdk · requests
**Frontend:** React 18 · Vite · Recharts · Lucide

---

## Assumptions

- **Google Drive** is documented as a fifth source in the UI but not implemented
  in the MVP — it requires a full OAuth 2.0 consent flow that isn't demo-friendly
  in a hackathon window. The other four connectors are real and complete. The
  OAuth flow is on the roadmap.
- **ChromaDB** runs as a local persistent store (no external DB to provision).
  This is the right call for a hackathon; swapping to a hosted vector DB
  (Pinecone, Weaviate) is a config change in `vector/store.py`.
- **Auth** is intentionally omitted — this is a single-tenant internal demo.
  Production notes are in `docs/ARCHITECTURE.md`.
