import React, { useEffect, useRef, useState } from "react";
import { api } from "../api";
import { timeAgo } from "../components.jsx";

const META = {
  local: { icon: "📄", name: "Seed documents", note: "Bundled demo docs — always available" },
  pdf: { icon: "📕", name: "PDF uploads", note: "Drop PDFs below; parsed with pdfplumber" },
  github: { icon: "🐙", name: "GitHub", note: "READMEs, PRs, issues, commits" },
  notion: { icon: "🗂️", name: "Notion", note: "Pages shared with the integration" },
  slack: { icon: "💬", name: "Slack", note: "Channel history + outgoing notifications" },
};

export default function Sources() {
  const [sources, setSources] = useState([]);
  const [syncing, setSyncing] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const [error, setError] = useState(null);
  const fileRef = useRef(null);

  const load = () => api.sources().then(setSources).catch(() => {});
  useEffect(() => { load(); }, []);

  async function sync() {
    setSyncing(true); setError(null);
    try {
      await api.sync(null, false);
      load();
    } catch (e) { setError(e.message); }
    setSyncing(false);
  }

  async function upload(file) {
    if (!file) return;
    setUploading(true); setError(null); setUploadResult(null);
    try {
      const result = await api.upload(file);
      setUploadResult(result);
      load();
    } catch (e) { setError(e.message); }
    setUploading(false);
  }

  return (
    <div>
      <h1 className="page-title">Sources</h1>
      <p className="page-sub">Connected platforms feeding the organizational memory.</p>

      {error && <div className="error-box">{error}</div>}

      <div style={{ marginBottom: 16 }}>
        <button className="btn" onClick={sync} disabled={syncing}>
          {syncing ? <>Syncing… <span className="spinner" /></> : "🔄 Sync now"}
        </button>
        <span className="muted" style={{ marginLeft: 12, fontSize: 12 }}>
          The Ingestion Agent pulls every configured source, and the Extraction Agent mines decisions & action items. First sync takes a couple of minutes.
        </span>
      </div>

      <div className="panel" style={{ marginBottom: 16 }}>
        <table>
          <thead><tr><th>Source</th><th>Status</th><th>Documents</th><th>Last ingested</th></tr></thead>
          <tbody>
            {sources.map((s) => (
              <tr key={s.name}>
                <td>{META[s.name]?.icon} <strong>{META[s.name]?.name || s.name}</strong>
                  <div className="muted">{META[s.name]?.note}</div></td>
                <td>
                  <span className={`status-dot ${s.configured ? "st-ok" : "st-off"}`}>
                    {s.configured ? "connected" : "not configured"}
                  </span>
                  {!s.configured && <div className="muted" style={{ fontSize: 11 }}>add credentials in .env</div>}
                </td>
                <td>{s.documents}</td>
                <td className="muted">{s.last_ingested ? timeAgo(s.last_ingested) : "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="panel">
        <h3 className="panel-title">Upload a PDF (Layer-2 demo)</h3>
        <p className="muted" style={{ marginTop: 0 }}>
          Uploading triggers the autonomous workflow: ingest → summarize → extract action items → notify the team.
        </p>
        <input ref={fileRef} type="file" accept="application/pdf" style={{ display: "none" }}
          onChange={(e) => upload(e.target.files?.[0])} />
        <button className="btn" onClick={() => fileRef.current?.click()} disabled={uploading}>
          {uploading ? <>Processing… <span className="spinner" /></> : "📕 Upload PDF"}
        </button>

        {uploadResult && (
          <div className="decision-note" style={{ marginTop: 14 }}>
            <div><strong>{uploadResult.title}</strong> → routed to <strong>{uploadResult.department}</strong>, {uploadResult.chunks} chunks indexed.</div>
            <div style={{ marginTop: 6 }}>{uploadResult.summary}</div>
            {uploadResult.action_items?.length > 0 && (
              <div style={{ marginTop: 6 }}>
                <strong>Action items:</strong>
                <ul style={{ margin: "4px 0 0", paddingLeft: 18 }}>
                  {uploadResult.action_items.map((a, i) => (
                    <li key={i}>{a.description} {a.owner && <span className="muted">— {a.owner}</span>} {a.deadline && <span className="muted">(due {a.deadline})</span>}</li>
                  ))}
                </ul>
              </div>
            )}
            {uploadResult.notification && (
              <div className="muted" style={{ marginTop: 6 }}>
                Notification {uploadResult.notification.delivered ? "delivered" : "recorded"} via {uploadResult.notification.via}.
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
