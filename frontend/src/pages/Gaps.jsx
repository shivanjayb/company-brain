import React, { useEffect, useState } from "react";
import { api } from "../api";
import { timeAgo } from "../components.jsx";

export default function Gaps() {
  const [gaps, setGaps] = useState([]);

  const load = () => api.gaps().then(setGaps).catch(() => {});
  useEffect(() => { load(); }, []);

  async function resolve(id) {
    await api.resolveGap(id);
    load();
  }

  const open = gaps.filter((g) => g.status === "open");

  return (
    <div>
      <h1 className="page-title">Knowledge Gaps</h1>
      <p className="page-sub">
        Questions the knowledge base couldn't answer confidently. This is your documentation roadmap — every row is a policy or fact nobody wrote down.
      </p>

      <div className="panel">
        {gaps.length === 0 ? (
          <div className="muted">No gaps logged yet. Ask something undocumented on the Ask page.</div>
        ) : (
          <table>
            <thead>
              <tr><th>Question</th><th>Department</th><th>Confidence</th><th>Asked</th><th>Status</th><th /></tr>
            </thead>
            <tbody>
              {gaps.map((g) => (
                <tr key={g.id}>
                  <td>{g.question}</td>
                  <td>{g.department || "—"}</td>
                  <td>{g.confidence != null ? `${Math.round(g.confidence * 100)}%` : "—"}</td>
                  <td className="muted">{timeAgo(g.created_at)}</td>
                  <td><span className={`status-dot ${g.status === "open" ? "st-open" : "st-resolved"}`}>{g.status}</span></td>
                  <td>
                    {g.status === "open" && (
                      <button className="btn ghost" onClick={() => resolve(g.id)}>Mark documented</button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
      {open.length > 0 && (
        <p className="muted" style={{ marginTop: 12 }}>
          {open.length} open gap{open.length > 1 ? "s" : ""} — write the missing doc, ingest it, then mark the gap documented.
        </p>
      )}
    </div>
  );
}
