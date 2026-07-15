import React, { useState } from "react";
import { api } from "../api";
import { ConfidenceRing, SourceChip } from "../components.jsx";

const SUGGESTIONS = [
  "What's the leave policy?",
  "Why does our public API use REST instead of GraphQL?",
  "What is the meal expense limit when travelling?",
  "When can we deploy to production?",
  "What is the parental leave policy for contractors?",
];

export default function Ask() {
  const [question, setQuestion] = useState("");
  const [history, setHistory] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  async function submit(q) {
    const text = (q ?? question).trim();
    if (!text || loading) return;
    setLoading(true);
    setError(null);
    setQuestion("");
    try {
      const result = await api.query(text);
      setHistory((h) => [result, ...h]);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div>
      <h1 className="page-title">Ask</h1>
      <p className="page-sub">Ask your company anything. Answers are routed to the right department's sources and always cite their evidence.</p>

      <div className="ask-row">
        <input
          className="input"
          placeholder="Ask your company anything…"
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && submit()}
        />
        <button className="btn" onClick={() => submit()} disabled={loading}>
          {loading ? <span className="spinner" /> : "Ask"}
        </button>
      </div>

      <div className="suggestions">
        {SUGGESTIONS.map((s) => (
          <button key={s} className="pill" onClick={() => submit(s)}>{s}</button>
        ))}
      </div>

      {error && <div className="error-box">{error}</div>}

      {history.map((r, i) => (
        <div key={i} className="panel answer-card">
          <div className="answer-head">
            <span className="dept-badge">{r.department}</span>
            <ConfidenceRing value={r.confidence} />
            {r.gap_logged && <span className="gap-flag">⚠ logged as knowledge gap</span>}
            <span className="muted" style={{ marginLeft: "auto", fontSize: 12 }}>{r.question}</span>
          </div>
          <div className="answer-body">{r.answer}</div>

          {r.related_decisions?.length > 0 && (
            <div className="decision-note">
              <strong>🧠 Decision memory:</strong>
              {r.related_decisions.map((d) => (
                <div key={d.id} style={{ marginTop: 6 }}>
                  <div>{d.what} <span className="muted">({d.when_ || "date unknown"}, {d.who || "unknown"})</span></div>
                  {d.rejected_alternatives?.length > 0 && (
                    <div className="muted">Rejected: {d.rejected_alternatives.join("; ")}</div>
                  )}
                </div>
              ))}
            </div>
          )}

          <div className="answer-footer">
            <span className="muted" style={{ fontSize: 12 }}>Sources:</span>
            {r.sources.length === 0 && <span className="muted">none found</span>}
            {r.sources.map((s) => <SourceChip key={s.doc_id} source={s} />)}
          </div>
        </div>
      ))}
    </div>
  );
}
