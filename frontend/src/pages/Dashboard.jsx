import React, { useEffect, useState } from "react";
import { api } from "../api";
import { StatTile, timeAgo } from "../components.jsx";

const EVENT_ICONS = { summary: "📝", notification: "📣", escalation: "🚨", sync: "🔄" };

export default function Dashboard({ go }) {
  const [stats, setStats] = useState(null);
  const [events, setEvents] = useState([]);

  useEffect(() => {
    api.stats().then(setStats).catch(() => {});
    api.events().then(setEvents).catch(() => {});
  }, []);

  const gapDepts = Object.entries(stats?.gaps_by_department || {});
  const maxGaps = Math.max(1, ...gapDepts.map(([, n]) => n));

  return (
    <div>
      <h1 className="page-title">Mission Control</h1>
      <p className="page-sub">Live view of the organizational memory.</p>

      <div className="tiles">
        <StatTile label="Documents indexed" value={stats?.documents}
          hint={Object.entries(stats?.documents_by_source || {}).map(([k, v]) => `${k}: ${v}`).join(" · ") || "run a sync to ingest"} />
        <StatTile label="Open knowledge gaps" value={stats?.gaps_open} hint="questions we couldn't answer" />
        <StatTile label="Decisions captured" value={stats?.decisions} hint="in the decision memory" />
        <StatTile label="Queries answered" value={stats?.queries_total}
          hint={stats?.avg_confidence != null ? `avg confidence ${Math.round(stats.avg_confidence * 100)}%` : ""} />
      </div>

      <div className="grid-2">
        <div className="panel">
          <h3 className="panel-title">Open gaps by department</h3>
          {gapDepts.length === 0 && <div className="muted">No open gaps. Ask something the knowledge base can't answer to see one appear.</div>}
          {gapDepts.map(([dept, n]) => (
            <div key={dept} className="bar-row">
              <span>{dept}</span>
              <div className="bar-track"><div className="bar-fill" style={{ width: `${(n / maxGaps) * 100}%` }} /></div>
              <span className="muted">{n}</span>
            </div>
          ))}
          {gapDepts.length > 0 && (
            <button className="btn ghost" style={{ marginTop: 10 }} onClick={() => go("gaps")}>Open the gap dashboard →</button>
          )}
        </div>

        <div className="panel">
          <h3 className="panel-title">Autonomous workflow activity</h3>
          {events.length === 0 && <div className="muted">No activity yet. Upload a PDF or run a sync — the Workflow Agent will summarize, extract action items and notify.</div>}
          {events.slice(0, 8).map((e) => (
            <div key={e.id} className="feed-item">
              <span className="feed-icon">{EVENT_ICONS[e.type] || "•"}</span>
              <div>
                <div>
                  {e.type === "summary" && <>Summarized <strong>{e.detail.title}</strong></>}
                  {e.type === "notification" && <>Notified #{e.detail.channel} about <strong>{e.detail.title}</strong> <span className="muted">({e.detail.via})</span></>}
                  {e.type === "escalation" && <>Escalated ownerless deadline: <strong>{e.detail.description}</strong></>}
                  {e.type === "sync" && <>Sync completed across {Object.keys(e.detail.results || {}).length} sources</>}
                </div>
                <div className="feed-time">{timeAgo(e.created_at)}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
