import React, { useState } from "react";
import Ask from "./pages/Ask.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import Decisions from "./pages/Decisions.jsx";
import Gaps from "./pages/Gaps.jsx";
import Sources from "./pages/Sources.jsx";

const NAV = [
  { id: "dashboard", label: "Dashboard", icon: "📊" },
  { id: "ask", label: "Ask", icon: "💬" },
  { id: "gaps", label: "Knowledge Gaps", icon: "🕳️" },
  { id: "decisions", label: "Decision Memory", icon: "🧠" },
  { id: "sources", label: "Sources", icon: "🔌" },
];

export default function App() {
  const [page, setPage] = useState("dashboard");

  return (
    <div className="layout">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-badge">🧠</div>
          <div>
            <div className="brand-name">Company Brain</div>
            <div className="brand-sub">Mission Control</div>
          </div>
        </div>
        {NAV.map((n) => (
          <button key={n.id}
            className={`nav-item ${page === n.id ? "active" : ""}`}
            onClick={() => setPage(n.id)}>
            <span>{n.icon}</span> {n.label}
          </button>
        ))}
        <div className="sidebar-footer">Organizational intelligence,<br />with receipts.</div>
      </aside>
      <main className="main">
        {page === "dashboard" && <Dashboard go={setPage} />}
        {page === "ask" && <Ask />}
        {page === "gaps" && <Gaps />}
        {page === "decisions" && <Decisions />}
        {page === "sources" && <Sources />}
      </main>
    </div>
  );
}
