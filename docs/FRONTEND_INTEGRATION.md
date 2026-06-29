# Wiring the Frontend to the Live Backend

`App.jsx` ships in **demo mode** — a self-contained in-memory knowledge base so
the UI always works in a presentation, even with no backend running. This is
deliberate: it guarantees a working demo. To connect it to the real FastAPI
backend, make the small swaps below using the included `api.js`.

## 1. Point the client at your backend

```bash
cd frontend
cp .env.example .env        # VITE_API_URL=http://localhost:8000
```

## 2. Import the client

At the top of `App.jsx`:

```js
import { api } from "./api.js";
```

## 3. Replace the mock query with a real call

In `ChatPage`, the demo uses the local `generateAI()` helper. Swap the body of
`send()` to call the backend:

```js
const send = async (txt) => {
  const q = (txt || input).trim();
  if (!q || loading) return;
  setInput("");
  setMsgs(p => [...p, { role: "user", id: Date.now(), text: q }]);
  setLoading(true);
  try {
    const r = await api.query(q);                 // ← real backend
    setMsgs(p => [...p, {
      role: "ai", id: Date.now() + 1,
      text: r.answer, conf: r.confidence,
      dept: r.department, sources: r.sources,
      isGap: r.is_knowledge_gap,
    }]);
    if (r.is_knowledge_gap) {
      const fresh = await api.gaps();             // refresh the gap list
      setGaps(fresh.gaps);
    }
  } catch (e) {
    setMsgs(p => [...p, {
      role: "ai", id: Date.now() + 1,
      text: `Error: ${e.message}`, conf: 0, dept: null, sources: [], isGap: false,
    }]);
  } finally {
    setLoading(false);
  }
};
```

The response shape from `/query` already matches the fields the UI renders
(`answer`, `confidence`, `department`, `sources`, `is_knowledge_gap`) — only the
key names differ (`conf`/`isGap`), handled in the map above.

## 4. Real PDF upload (Sources page)

```js
const upload = async (file) => {
  setUploading(true);
  try {
    await api.ingestPdf(file, "general");
    const h = await api.health();
    // update the PDF source's doc count from h.total_documents, etc.
  } finally { setUploading(false); }
};
```

Wire it to a real file input:

```jsx
<input type="file" accept="application/pdf"
       onChange={(e) => e.target.files[0] && upload(e.target.files[0])} />
```

## 5. Load gaps + sources on mount (Dashboard / Gaps)

```js
useEffect(() => {
  api.gaps().then(d => setGaps(d.gaps)).catch(() => {});
  api.health().then(setHealth).catch(() => {});
}, []);
```

## 6. Connect a source (Sources page)

```js
const connectGithub = (repo) => api.ingestGithub(repo).then(() => api.health());
const connectNotion = () => api.ingestNotion().then(() => api.health());
const connectSlack  = (ch) => api.ingestSlack(ch).then(() => api.health());
```

That's the whole integration. Keep demo mode as a fallback for unreliable
conference Wi-Fi — a `USE_BACKEND` flag at the top of `App.jsx` lets you switch
between the two in one line.
