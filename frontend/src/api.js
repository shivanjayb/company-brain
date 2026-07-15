const BASE = import.meta.env.VITE_API_URL || "";
const TIMEOUT_MS = 60_000; // never let a button spin forever

async function req(path, options = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let r;
  try {
    r = await fetch(`${BASE}${path}`, {
      headers: options.body instanceof FormData ? {} : { "Content-Type": "application/json" },
      signal: controller.signal,
      ...options,
    });
  } catch (e) {
    if (e.name === "AbortError") {
      throw new Error(
        `Request timed out after ${TIMEOUT_MS / 1000}s. The backend may be down, or Gemini ` +
        "is slow/rate-limited — check the backend terminal for the real error."
      );
    }
    throw new Error(
      "Could not reach the backend at all — is `python run.py` still running in the backend terminal?"
    );
  } finally {
    clearTimeout(timer);
  }
  if (!r.ok) {
    const detail = await r.json().catch(() => ({}));
    throw new Error(detail.detail || `${r.status} ${r.statusText}`);
  }
  return r.json();
}

export const api = {
  health: () => req("/api/health"),
  query: (question) => req("/api/query", { method: "POST", body: JSON.stringify({ question }) }),
  sync: (sources = null, runWorkflows = false) =>
    req("/api/ingest/sync", {
      method: "POST",
      body: JSON.stringify({ sources, run_workflows: runWorkflows }),
    }),
  upload: (file) => {
    const fd = new FormData();
    fd.append("file", file);
    return req("/api/ingest/upload", { method: "POST", body: fd });
  },
  gaps: () => req("/api/gaps"),
  resolveGap: (id) => req(`/api/gaps/${id}/resolve`, { method: "POST" }),
  decisions: () => req("/api/decisions"),
  decisionGraph: () => req("/api/decisions/graph"),
  sources: () => req("/api/sources"),
  documents: () => req("/api/documents"),
  events: () => req("/api/workflows/events"),
  actions: () => req("/api/workflows/actions"),
  scanDeadlines: () => req("/api/workflows/scan-deadlines", { method: "POST" }),
  stats: () => req("/api/stats"),
};
