// Shared UI atoms: confidence ring, source chip, stat tile.
import React from "react";

export function ConfidenceRing({ value }) {
  const pct = Math.round((value ?? 0) * 100);
  const color = value >= 0.8 ? "var(--good)" : value >= 0.5 ? "var(--warning)" : "var(--critical)";
  const r = 9, c = 2 * Math.PI * r;
  return (
    <span className="conf" title={`Confidence ${pct}%`}>
      <svg className="conf-ring" width="24" height="24" viewBox="0 0 24 24" aria-hidden="true">
        <circle cx="12" cy="12" r={r} fill="none" stroke="var(--panel-2)" strokeWidth="3" />
        <circle
          cx="12" cy="12" r={r} fill="none" stroke={color} strokeWidth="3"
          strokeDasharray={c} strokeDashoffset={c * (1 - (value ?? 0))} strokeLinecap="round"
        />
      </svg>
      <span style={{ color }}>Confidence {pct}%</span>
    </span>
  );
}

export function SourceChip({ source }) {
  const icons = { local: "📄", pdf: "📕", github: "🐙", notion: "🗂️", slack: "💬" };
  const inner = (
    <>
      <span>{icons[source.source] || "📄"}</span>
      <span>{source.title}</span>
      {source.updated && <span className="muted">• Updated {source.updated}</span>}
    </>
  );
  return source.url ? (
    <a className="source-chip" href={source.url} target="_blank" rel="noreferrer">{inner} ↗</a>
  ) : (
    <span className="source-chip">{inner}</span>
  );
}

export function StatTile({ label, value, hint }) {
  return (
    <div className="tile">
      <div className="tile-label">{label}</div>
      <div className="tile-value">{value ?? "—"}</div>
      {hint && <div className="tile-hint">{hint}</div>}
    </div>
  );
}

export function timeAgo(iso) {
  if (!iso) return "";
  const s = (Date.now() - new Date(iso).getTime()) / 1000;
  if (s < 60) return "just now";
  if (s < 3600) return `${Math.floor(s / 60)}m ago`;
  if (s < 86400) return `${Math.floor(s / 3600)}h ago`;
  return `${Math.floor(s / 86400)}d ago`;
}
