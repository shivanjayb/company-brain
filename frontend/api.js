// Real API client for the Company Brain backend.
// Set VITE_API_URL in a .env file (defaults to http://localhost:8000).

const BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function req(path, options = {}) {
  const res = await fetch(`${BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(options.headers || {}) },
    ...options,
  });
  if (!res.ok) {
    let detail = res.statusText;
    try { detail = (await res.json()).detail || detail; } catch {}
    throw new Error(detail);
  }
  return res.json();
}

export const api = {
  health: () => req("/health"),

  // Ask a question — returns { answer, confidence, department, sources, is_knowledge_gap }
  query: (question, department = null) =>
    req("/query", { method: "POST", body: JSON.stringify({ question, department }) }),

  // Knowledge gaps
  gaps: () => req("/gaps"),
  deleteGap: (id) => req(`/gaps/${id}`, { method: "DELETE" }),

  // Ingestion
  ingestNotion: (page_id = null) =>
    req("/ingest/notion", { method: "POST", body: JSON.stringify({ page_id }) }),
  ingestGithub: (repo) =>
    req("/ingest/github", { method: "POST", body: JSON.stringify({ repo }) }),
  ingestSlack: (channel_id) =>
    req("/ingest/slack", { method: "POST", body: JSON.stringify({ channel_id }) }),

  // PDF upload (multipart — no JSON Content-Type)
  ingestPdf: async (file, department = "general") => {
    const form = new FormData();
    form.append("file", file);
    form.append("department", department);
    const res = await fetch(`${BASE}/ingest/pdf?department=${department}`, {
      method: "POST", body: form,
    });
    if (!res.ok) throw new Error((await res.json()).detail || "Upload failed");
    return res.json();
  },
};
