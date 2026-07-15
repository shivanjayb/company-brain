# Demo Script — Company Brain (≈5 minutes)

**Before the demo:** backend + frontend running, `Sync now` already executed (so the index
is warm), Slack workspace open in another tab if connected.

## 0. Framing (20s)
> "Every company's knowledge is scattered across Notion, GitHub, Slack and PDFs. When
> someone asks 'why did we build it this way?', the answer usually left with an employee.
> Company Brain is the organizational memory that never resigns."

Show the **Dashboard**: documents indexed per source, decisions captured, gaps open.

## 1. Department-aware routing + cited answers (90s)
Go to **Ask**.

1. Ask **"What's the leave policy?"**
   - Point at the **HR badge** (the query was routed — only HR sources were searched).
   - Point at the **confidence ring** and the **source chip**: title • updated date • link.
2. Ask **"Why does our public API use REST instead of GraphQL?"**
   - Routed to Engineering. The answer cites ADR-014 **and** the Decision Memory panel
     shows what was decided, when, by whom, why — and the **rejected alternatives**
     (GraphQL gateway, gRPC-only).
   > "This is the question that's normally unanswerable after the architect leaves."

## 2. Source transparency under conflict (60s)
Ask **"What is the meal expense limit when travelling?"**
- Two sources disagree: the 2025 policy PDF says **$50**, the current Finance doc says **$75**.
- The answer prefers the newer source and explicitly flags that an older document disagrees.
> "It doesn't just answer — it tells you which document to trust and which one is stale."

## 3. Knowledge gap detection (45s)
Ask **"What is the parental leave policy for contractors?"**
- Nobody documented this. Instead of hallucinating, the answer says it isn't documented,
  confidence drops, and the ⚠ badge shows it was **logged as a knowledge gap**.
- Switch to the **Knowledge Gaps** page: the question is now on the documentation roadmap,
  grouped by department on the dashboard.
> "Most RAG demos hide what they don't know. We turn it into a to-do list for the company."

## 4. Autonomous workflows (60s)
Go to **Sources** and upload `seed_data/pdfs/q1-2026-business-review.pdf`
(or any fresh PDF).
- Live: the Workflow Agent ingests it, routes it to Finance, writes a summary, extracts
  action items **with owners and deadlines**, and posts a Slack notification
  (show the Slack tab if connected; otherwise show the recorded notification in the
  activity feed).
- Bonus: `POST /api/workflows/scan-deadlines` (or curl it) — the ClickHouse-retention
  action item is due May 31 **with no owner** → escalation fires.

## 5. Decision graph (30s)
Open **Decision Memory**: the force graph of every captured decision, colored by
department, linked by shared topics. Hover a node → what/when/who/why/rejected.

## Close (15s)
> "Five agents on LangGraph — ingestion, extraction, query, workflow, memory — over
> GitHub, Notion, Slack and PDFs. Confidence-scored, source-cited, and it tells you
> what your company still hasn't written down."

## Q&A crib notes
- Embeddings: local MiniLM via Chroma (no embedding API dependency); answers: Gemini.
- Routing = LLM classification → metadata-filtered vector search, with unfiltered fallback.
- Confidence = 0.65 × model self-assessment + 0.35 × retrieval similarity; gap threshold 0.45.
- Continuous ingestion: "Sync now" in the demo; webhook-driven in production.
