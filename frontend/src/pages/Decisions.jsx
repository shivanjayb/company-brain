import React, { useEffect, useMemo, useRef, useState } from "react";
import { api } from "../api";

const DEPT_COLORS = {
  HR: "#e66767",
  Engineering: "#3987e5",
  Finance: "#199e70",
  Product: "#9085e9",
  General: "#c98500",
};

// Tiny force-directed layout: enough iterations for <100 nodes, run once per data load.
function layout(nodes, edges, W, H) {
  const pos = nodes.map((_, i) => ({
    x: W / 2 + Math.cos((i / nodes.length) * 2 * Math.PI) * (W / 3),
    y: H / 2 + Math.sin((i / nodes.length) * 2 * Math.PI) * (H / 3),
    vx: 0, vy: 0,
  }));
  const idx = Object.fromEntries(nodes.map((n, i) => [n.id, i]));
  for (let it = 0; it < 250; it++) {
    // repulsion
    for (let i = 0; i < pos.length; i++) {
      for (let j = i + 1; j < pos.length; j++) {
        let dx = pos[i].x - pos[j].x, dy = pos[i].y - pos[j].y;
        const d2 = Math.max(100, dx * dx + dy * dy);
        const f = 24000 / d2;
        const d = Math.sqrt(d2);
        dx /= d; dy /= d;
        pos[i].vx += dx * f; pos[i].vy += dy * f;
        pos[j].vx -= dx * f; pos[j].vy -= dy * f;
      }
    }
    // spring along edges
    for (const e of edges) {
      const a = pos[idx[e.source]], b = pos[idx[e.target]];
      if (!a || !b) continue;
      const dx = b.x - a.x, dy = b.y - a.y;
      const d = Math.max(1, Math.hypot(dx, dy));
      const f = (d - 140) * 0.02;
      a.vx += (dx / d) * f; a.vy += (dy / d) * f;
      b.vx -= (dx / d) * f; b.vy -= (dy / d) * f;
    }
    // centering + integrate with damping
    for (const p of pos) {
      p.vx += (W / 2 - p.x) * 0.005;
      p.vy += (H / 2 - p.y) * 0.005;
      p.x = Math.min(W - 30, Math.max(30, p.x + p.vx * 0.5));
      p.y = Math.min(H - 30, Math.max(30, p.y + p.vy * 0.5));
      p.vx *= 0.6; p.vy *= 0.6;
    }
  }
  return pos;
}

export default function Decisions() {
  const [graph, setGraph] = useState({ nodes: [], edges: [] });
  const [hover, setHover] = useState(null);
  const wrapRef = useRef(null);
  const W = 760, H = 460;

  useEffect(() => { api.decisionGraph().then(setGraph).catch(() => {}); }, []);

  const pos = useMemo(() => layout(graph.nodes, graph.edges, W, H), [graph]);
  const idx = useMemo(() => Object.fromEntries(graph.nodes.map((n, i) => [n.id, i])), [graph]);

  return (
    <div>
      <h1 className="page-title">Decision Memory</h1>
      <p className="page-sub">
        Every important decision as a structured node — what, when, who, why, and the rejected alternatives.
        Edges connect decisions that share a topic, so history resurfaces before mistakes repeat.
      </p>

      <div className="panel graph-wrap" ref={wrapRef}>
        <h3 className="panel-title">Decision graph</h3>
        {graph.nodes.length === 0 ? (
          <div className="muted">No decisions captured yet — run a sync to let the Extraction Agent mine them from your documents.</div>
        ) : (
          <svg width="100%" viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Decision graph">
            {graph.edges.map((e, i) => {
              const a = pos[idx[e.source]], b = pos[idx[e.target]];
              if (!a || !b) return null;
              return <line key={i} x1={a.x} y1={a.y} x2={b.x} y2={b.y}
                stroke="rgba(255,255,255,0.12)" strokeWidth="1.5" />;
            })}
            {graph.nodes.map((n, i) => (
              <g key={n.id} transform={`translate(${pos[i].x},${pos[i].y})`}
                 onMouseEnter={() => setHover({ node: n, x: pos[i].x, y: pos[i].y })}
                 onMouseLeave={() => setHover(null)} style={{ cursor: "pointer" }}>
                <circle r="16" fill="transparent" />
                <circle r="9" fill={DEPT_COLORS[n.department] || "#898781"}
                  stroke="var(--panel)" strokeWidth="2" />
              </g>
            ))}
          </svg>
        )}
        {hover && (
          <div className="graph-tip" style={{ left: `${(hover.x / W) * 100}%`, top: `${(hover.y / H) * 100}%` }}>
            <strong>{hover.node.what}</strong>
            <div className="muted">{hover.node.when || "date unknown"} · {hover.node.who || "unknown"}</div>
            {hover.node.why && <div style={{ marginTop: 4 }}>{hover.node.why}</div>}
            {hover.node.rejected_alternatives?.length > 0 && (
              <div className="muted" style={{ marginTop: 4 }}>Rejected: {hover.node.rejected_alternatives.join("; ")}</div>
            )}
          </div>
        )}
        <div style={{ display: "flex", gap: 14, marginTop: 10, flexWrap: "wrap" }}>
          {Object.entries(DEPT_COLORS).map(([d, c]) => (
            <span key={d} style={{ fontSize: 12, color: "var(--ink-2)" }}>
              <span style={{ display: "inline-block", width: 9, height: 9, borderRadius: "50%", background: c, marginRight: 5 }} />
              {d}
            </span>
          ))}
        </div>
      </div>

      {graph.nodes.length > 0 && (
        <div className="panel" style={{ marginTop: 16 }}>
          <h3 className="panel-title">All decisions</h3>
          <table>
            <thead><tr><th>What</th><th>When</th><th>Who</th><th>Rejected alternatives</th><th>Tags</th></tr></thead>
            <tbody>
              {graph.nodes.map((n) => (
                <tr key={n.id}>
                  <td><strong>{n.what}</strong>{n.why && <div className="muted">{n.why}</div>}</td>
                  <td>{n.when || "—"}</td>
                  <td>{n.who || "—"}</td>
                  <td className="muted">{n.rejected_alternatives?.join("; ") || "—"}</td>
                  <td className="muted">{n.tags?.join(", ")}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
