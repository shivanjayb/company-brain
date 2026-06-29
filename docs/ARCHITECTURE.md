# Architecture

## Request lifecycle (a query)

```
POST /query {question}
   │
   ▼
LangGraph: StateGraph(AgentState)
   │
   ├─ retrieval_node
   │     ├─ router.detect_department(question)        keyword scoring → dept | None
   │     ├─ store.query(question, department, k=5)     ChromaDB cosine search
   │     └─ widen to full corpus if dept filter empty  (recall safety net)
   │
   └─ query_node
         ├─ confidence = calibrate(top-chunk similarity)   per embedding model
         ├─ GPT-4o-mini answers ONLY from retrieved context
         ├─ is_gap = confidence < threshold  OR  LLM refused
         └─ on gap → gap_tracker.log_gap(question, dept)
   │
   ▼
{ answer, confidence, department, sources[], is_knowledge_gap }
```

The graph is the literal implementation of the problem statement's multi-agent
design. If LangGraph fails to import (version drift), `run_query` falls back to
calling the two nodes in sequence — identical behaviour, zero downtime.

## Ingestion pipeline

```
connector → list[{content, metadata}]
          → chunker (RecursiveCharacterTextSplitter, ~500-tok, 50 overlap)
          → store.add_documents → ChromaDB (auto-embeds via embedding fn)
```

Every connector returns the same shape, so the chunk→embed→store half is shared
across all four sources (no duplicated ingestion logic).

## Data model

ChromaDB is schemaless, but every chunk carries a **consistent metadata
contract** — this is effectively the schema:

| Field | Type | Purpose |
|-------|------|---------|
| `source` | str | human-readable document name (shown in UI) |
| `platform` | str | `pdf` / `notion` / `github` / `slack` (badge + icon) |
| `page` | str | location within source (e.g. "Page 3", "HR > Leave") |
| `department` | str | `hr` / `engineering` / `finance` / `product` / `general` — **the filter key for routing** |
| `updated` | str | last-updated label shown next to each citation |

Collection: `company_brain`, distance metric: **cosine** (`hnsw:space: cosine`).

Knowledge gaps persist separately in `data/gaps.json`:

```json
{ "id": 1, "query": "...", "count": 3, "department": "Finance", "date": "Jun 15" }
```

Severity (`high/med/low`) is derived from `count` at read time, so it's always
current.

## Confidence calibration — why it's not just `1 - distance`

Two problems with the naive approach, both fixed:

1. **Averaging dilutes a strong hit.** Top-5 retrieval mixes one great match
   with four weak ones; averaging similarity buries the signal. We score from
   the **best** chunk (plus a small corroboration bonus if #2 is also strong).
2. **Models live on different scales.** Local MiniLM cosine similarity tops out
   ~0.6 for an excellent match; OpenAI's runs higher. A single fixed threshold
   misfires. We calibrate per embedding model:
   `openai → (0.15, 0.85)`, `local-minilm → (0.20, 0.62)` mapping
   similarity → 0–100%.

## Knowledge gap detection — two signals

- **Retrieval signal:** calibrated confidence below `GAP_THRESHOLD` (default 40).
- **Generation signal:** the LLM is instructed to reply *"I don't have
  documentation on this topic"* when the context doesn't answer the question —
  caught verbatim. This is what distinguishes "topically related but doesn't
  actually answer" (e.g. a roadmap doc when asked about budget) from a real
  answer. Available only when an LLM key is set; the local fallback relies on the
  retrieval signal alone.

## Error handling & resilience

- Every connector wraps external calls in try/except, logs, and degrades to an
  empty result rather than crashing the request.
- Missing API keys return a clean `400` with an actionable message — never a 500.
- A global exception handler catches anything unhandled and returns structured
  JSON.
- Request/response logging middleware traces every call.
- The system runs with **zero API keys** (local embeddings + extractive answers),
  so a demo never hard-blocks on a missing credential.

## Production notes (out of scope for the hackathon)

- **Auth:** add OAuth2 / API-key middleware; scope ingestion + queries per tenant.
- **Vector DB:** swap ChromaDB for a hosted store in `vector/store.py` (one class).
- **Async ingestion:** move connector pulls to a background worker (Celery/RQ) for
  large corpora; the problem statement's "Ingestion Agent" watching for live file
  changes lives here.
- **Decision memory:** the causal decision graph (layer 3) is modelled in the UI
  and seed data; a full implementation would persist decision nodes with edges to
  alternatives and outcomes.
