import { useState, useRef, useEffect } from "react";
import { api } from "./api.js";
import { Brain, Send, Upload, AlertTriangle, CheckCircle2, FileText, TrendingUp, Zap, Shield, X, Plus, RefreshCw, Home, Activity, Settings, MessageSquare, Database, ArrowRight, Eye, EyeOff, Hash } from "lucide-react";
import { AreaChart, Area, XAxis, YAxis, Tooltip, ResponsiveContainer, PieChart, Pie, Cell } from "recharts";

// ── Colors ─────────────────────────────────────────────────
const C = {
  bg: '#09090b', s1: '#111113', s2: '#18181b',
  b1: '#27272a', b2: '#3f3f46',
  t1: '#f4f4f5', t2: '#a1a1aa', t3: '#52525b',
  pri: '#6366f1', acc: '#ec4899',
  suc: '#10b981', war: '#f59e0b', err: '#ef4444',
};

// ── Knowledge Base ─────────────────────────────────────────
const KB = {
  hr: {
    kw: ['leave','vacation','pto','sick','holiday','benefits','policy','onboard','salary','hire'],
    answers: [
      { text: "Employees receive 18 days annual paid leave, with 5-day carryover. Sick leave is 12 days (non-rollover). Parental leave: 26 weeks primary, 4 weeks secondary. All requests via HRIS portal with 5 working days notice.", conf: 93, sources: [{ name: "Employee Handbook 2024", platform: "notion", page: "HR > Leave Policy", updated: "Mar 2024" }] },
      { text: "Engineering onboarding runs 30 days. Week 1: dev environment and codebase walkthrough. Weeks 2–3: first ticket (tagged 'good-first-issue') and code reviews. Week 4: independent feature deployment with pair support. Full checklist in Notion under HR > Onboarding.", conf: 88, sources: [{ name: "Engineering Onboarding Guide", platform: "notion", page: "HR > Onboarding", updated: "Jan 2024" }] },
    ],
  },
  engineering: {
    kw: ['deploy','release','api','code','architecture','microservice','database','pr','git','pipeline','ci','cd','bug','performance'],
    answers: [
      { text: "Deployments use blue-green via GitHub Actions. Pipeline: unit tests → integration tests → Docker build → ECR push → staging → smoke tests → manual approval gate → production. Auto-rollback triggers if error rate exceeds 2% within 15 minutes post-deploy.", conf: 84, sources: [{ name: "deployment.yml", platform: "github", page: ".github/workflows", updated: "May 2024" }, { name: "#engineering-releases", platform: "slack", page: "Channel", updated: "Jun 2024" }] },
      { text: "The API follows REST on v2. Auth: OAuth 2.0 with JWT (15-min expiry, 30-day refresh). Rate limits: 1000 req/min authenticated, 60 public. All responses use a consistent envelope: { data, meta, error }. Full spec in the GitHub wiki.", conf: 91, sources: [{ name: "API Design Spec v2", platform: "github", page: "wiki/API-Design", updated: "Apr 2024" }] },
    ],
  },
  product: {
    kw: ['roadmap','feature','sprint','backlog','release','milestone','quarter','q3','q4','launch'],
    answers: [
      { text: "Q3 2024 roadmap: (1) Mobile parity — iOS/Android feature parity by end of July. (2) Advanced analytics — cohort analysis and retention dashboards, August GA. (3) API v2 — public API with OAuth and rate limiting, September. Tracked in Notion under Product > Q3 Roadmap.", conf: 79, sources: [{ name: "Q3 2024 Roadmap", platform: "notion", page: "Product > Roadmap", updated: "Apr 2024" }] },
    ],
  },
  finance: { kw: ['budget','invoice','revenue','expense','cost','payment','financial','profit','quarterly'], answers: [] },
};

const detectDept = (q) => {
  const l = q.toLowerCase();
  for (const [dept, d] of Object.entries(KB)) {
    if (d.kw.some(k => l.includes(k))) return dept;
  }
  return null;
};

const generateAI = (query) => {
  const dept = detectDept(query);
  if (!dept || !KB[dept].answers.length) return null;
  const a = KB[dept].answers[Math.floor(Math.random() * KB[dept].answers.length)];
  return { ...a, dept };
};

// ── Initial Data ────────────────────────────────────────────
const INIT_MSGS = [
  { role: 'user', id: 1, text: "What is our leave policy for sick leave?" },
  { role: 'ai', id: 2, text: "Employees receive 12 days of paid sick leave per calendar year. For absences beyond 3 consecutive days, a medical certificate is required. Unused sick leave does not carry over. Part-time employees receive leave on a pro-rata basis.", conf: 93, dept: 'hr', sources: [{ name: "Employee Handbook 2024", platform: "notion", page: "HR > Leave Policy", updated: "Mar 2024" }], isGap: false },
  { role: 'user', id: 3, text: "Why did we migrate from monolith to microservices?" },
  { role: 'ai', id: 4, text: "The migration was driven by: (1) scalability bottlenecks in the payments module under peak load, (2) need for independent deployment of the notification service, (3) team autonomy across backend squads. ADR-023 (Nov 2023) documents the rejected alternatives including a modular monolith approach.", conf: 78, dept: 'engineering', sources: [{ name: "ADR-023: Microservices Migration", platform: "github", page: "docs/architecture", updated: "Nov 2023" }, { name: "#engineering-decisions", platform: "slack", page: "Channel", updated: "Nov 2023" }], isGap: false },
  { role: 'user', id: 5, text: "What is the Q3 marketing budget?" },
  { role: 'ai', id: 6, text: "No documentation found for this topic across any connected source. This has been flagged as a knowledge gap — budget allocation documents may not have been ingested.", conf: 8, dept: 'finance', sources: [], isGap: true },
];

const INIT_GAPS = [
  { id: 1, query: "Q3 budget allocation for marketing", count: 7, dept: "Finance", date: "Jun 15", sev: "high" },
  { id: 2, query: "Vendor contract renewal process", count: 5, dept: "Operations", date: "Jun 14", sev: "high" },
  { id: 3, query: "Data retention policy for user data", count: 4, dept: "Legal", date: "Jun 13", sev: "high" },
  { id: 4, query: "Performance review scoring rubric", count: 3, dept: "HR", date: "Jun 12", sev: "med" },
  { id: 5, query: "Disaster recovery procedure", count: 2, dept: "Engineering", date: "Jun 11", sev: "med" },
  { id: 6, query: "Expense reimbursement timeline", count: 2, dept: "Finance", date: "Jun 10", sev: "low" },
];

const INIT_SRCS = [
  { id: "pdf", name: "PDFs", sym: "PDF", on: true, docs: 12, sync: "2m ago", col: C.err },
  { id: "notion", name: "Notion", sym: "N", on: true, docs: 47, sync: "5m ago", col: "#e2e8f0" },
  { id: "github", name: "GitHub", sym: "GH", on: true, docs: 23, sync: "12m ago", col: "#f0f6ff" },
  { id: "slack", name: "Slack", sym: "SL", on: false, docs: 0, sync: null, col: "#ecb22e" },
  { id: "gdrive", name: "Google Drive", sym: "GD", on: false, docs: 0, sync: null, col: "#4285f4" },
];

const TREND = [
  { d: "Mon", q: 23 }, { d: "Tue", q: 45 }, { d: "Wed", q: 38 },
  { d: "Thu", q: 61 }, { d: "Fri", q: 52 }, { d: "Sat", q: 18 }, { d: "Sun", q: 29 },
];

const DPIE = [
  { name: "Engineering", v: 38, c: C.pri }, { name: "HR", v: 27, c: C.suc },
  { name: "Finance", v: 20, c: C.war }, { name: "Product", v: 15, c: C.acc },
];

// ── Utilities ───────────────────────────────────────────────
const di = (d) => ({
  hr: { l: "HR", c: C.suc }, engineering: { l: "Engineering", c: C.pri },
  finance: { l: "Finance", c: C.war }, product: { l: "Product", c: C.acc },
  legal: { l: "Legal", c: '#3b82f6' }, operations: { l: "Operations", c: '#8b5cf6' },
}[d?.toLowerCase()] || { l: d || "General", c: C.t3 });

const cc = (n) => n >= 70 ? C.suc : n >= 40 ? C.war : C.err;

const pi = (p) => ({
  notion: { s: "N", bg: "#0a0a0a" }, github: { s: "GH", bg: "#0d1117" },
  slack: { s: "SL", bg: "#1a0e24" }, pdf: { s: "📄", bg: "#1c0a0a" },
  gdrive: { s: "GD", bg: "#0d1b2e" },
}[p] || { s: "?", bg: C.s2 });

const sevc = { high: C.err, med: C.war, low: C.suc };

// ── UI Primitives ───────────────────────────────────────────
const Badge = ({ label, color = C.t3 }) => (
  <span style={{ fontSize: 10, fontWeight: 600, letterSpacing: 0.5, padding: '2px 8px', borderRadius: 4, background: color + '22', color }}>{label}</span>
);

const Card = ({ children, style }) => (
  <div style={{ background: C.s1, border: `1px solid ${C.b1}`, borderRadius: 10, ...style }}>{children}</div>
);

const Btn = ({ children, onClick, variant = 'primary', style, disabled, sm }) => {
  const vs = {
    primary: { background: C.pri, color: '#fff', border: 'none' },
    ghost: { background: 'transparent', color: C.t2, border: `1px solid ${C.b1}` },
    danger: { background: C.err + '20', color: C.err, border: `1px solid ${C.err}40` },
    success: { background: C.suc + '20', color: C.suc, border: `1px solid ${C.suc}40` },
  }[variant];
  return (
    <button onClick={onClick} disabled={disabled} style={{ padding: sm ? '5px 11px' : '9px 16px', borderRadius: 7, fontSize: sm ? 12 : 13, fontWeight: 500, cursor: disabled ? 'not-allowed' : 'pointer', opacity: disabled ? 0.5 : 1, display: 'flex', alignItems: 'center', gap: 6, fontFamily: 'inherit', ...vs, ...style }}>
      {children}
    </button>
  );
};

const ConfBar = ({ score }) => (
  <div style={{ display: 'flex', alignItems: 'center', gap: 8, flex: 1 }}>
    <div style={{ flex: 1, height: 3, background: C.b1, borderRadius: 2 }}>
      <div style={{ width: `${score}%`, height: '100%', borderRadius: 2, background: cc(score), transition: 'width 0.6s ease' }} />
    </div>
    <span style={{ fontSize: 11, fontWeight: 600, color: cc(score), width: 32 }}>{score}%</span>
  </div>
);

const Spin = ({ size = 14 }) => (
  <div style={{ width: size, height: size, borderRadius: '50%', border: `2px solid ${C.b1}`, borderTopColor: C.pri, animation: 'spin 0.8s linear infinite', flexShrink: 0 }} />
);

const Dot = ({ on }) => <div style={{ width: 6, height: 6, borderRadius: '50%', flexShrink: 0, background: on ? C.suc : C.b2 }} />;

// ── Landing ─────────────────────────────────────────────────
const Landing = ({ onLaunch }) => {
  const features = [
    { icon: <Hash size={17} />, title: "Department routing", desc: "Queries auto-route to HR, Engineering, Finance, or Product context — not a brute-force full-corpus search.", col: C.pri },
    { icon: <Shield size={17} />, title: "Confidence scoring", desc: "Every answer shows a confidence score and exact source with direct link and last-updated timestamp.", col: C.suc },
    { icon: <TrendingUp size={17} />, title: "Knowledge gap detection", desc: "Unanswerable queries are logged as gaps. Over time you get a live map of what your company knows and what it's missing.", col: C.acc },
  ];
  const layers = [
    { n: "01", t: "Know everything", d: "Vector-embedded knowledge across 5 sources with structured entity extraction — decisions, deadlines, people, projects.", col: C.pri },
    { n: "02", t: "Automate workflows", d: "Five LangGraph agents: Ingestion, Extraction, Query, Workflow, Memory — all sharing a common state graph.", col: C.acc },
    { n: "03", t: "Decision memory", d: "Significant decisions stored as causal graph nodes — what, when, who, why, and what alternatives were rejected.", col: C.suc },
  ];
  return (
    <div style={{ minHeight: '100vh', background: C.bg, color: C.t1, fontFamily: 'system-ui, sans-serif', display: 'flex', flexDirection: 'column' }}>
      <nav style={{ padding: '14px 40px', display: 'flex', alignItems: 'center', justifyContent: 'space-between', borderBottom: `1px solid ${C.b1}` }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 10 }}>
          <div style={{ width: 30, height: 30, borderRadius: 8, background: 'linear-gradient(135deg, #6366f1, #ec4899)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Brain size={16} color="#fff" />
          </div>
          <span style={{ fontWeight: 700, fontSize: 15, letterSpacing: '-0.3px' }}>Company Brain</span>
          <span style={{ fontSize: 10, background: C.b1, color: C.t3, padding: '2px 7px', borderRadius: 4, fontWeight: 500 }}>NEXUS HACKATHON</span>
        </div>
        <Btn onClick={onLaunch} style={{ padding: '8px 20px' }}>
          Launch demo <ArrowRight size={14} />
        </Btn>
      </nav>

      <div style={{ flex: 1, display: 'flex', flexDirection: 'column', alignItems: 'center', padding: '72px 40px 56px', textAlign: 'center' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: 8, padding: '5px 14px', border: `1px solid ${C.pri}40`, borderRadius: 20, background: C.pri + '10', marginBottom: 24 }}>
          <Dot on={true} />
          <span style={{ fontSize: 12, color: C.pri, fontWeight: 500 }}>AI-powered organisational intelligence</span>
        </div>

        <h1 style={{ fontSize: 60, fontWeight: 800, letterSpacing: '-2.5px', lineHeight: 1.05, maxWidth: 700, marginBottom: 20 }}>
          <span style={{ color: C.t1 }}>Your company's</span><br />
          <span style={{ color: C.pri }}>AI brain</span>
        </h1>

        <p style={{ color: C.t2, fontSize: 18, maxWidth: 500, lineHeight: 1.7, marginBottom: 36 }}>
          One agent that knows everything across Notion, GitHub, Slack, Google Drive, and PDFs. Ask anything. Get cited answers. Discover what's missing.
        </p>

        <div style={{ display: 'flex', gap: 12, marginBottom: 60 }}>
          <Btn onClick={onLaunch} style={{ padding: '11px 26px', fontSize: 15 }}>
            <Brain size={16} /> Open live demo
          </Btn>
          <Btn variant="ghost" style={{ padding: '11px 22px', fontSize: 15 }}>View architecture</Btn>
        </div>

        <div style={{ display: 'flex', gap: 0, border: `1px solid ${C.b1}`, borderRadius: 12, background: C.s1, overflow: 'hidden', marginBottom: 64 }}>
          {[["5", "Platforms"], ["82", "Docs indexed"], ["< 2s", "Response time"], ["3", "Differentiators"]].map(([n, l], i) => (
            <div key={l} style={{ padding: '18px 32px', textAlign: 'center', borderRight: i < 3 ? `1px solid ${C.b1}` : 'none' }}>
              <div style={{ fontSize: 26, fontWeight: 800, color: C.pri }}>{n}</div>
              <div style={{ fontSize: 12, color: C.t3, marginTop: 3 }}>{l}</div>
            </div>
          ))}
        </div>

        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 14, maxWidth: 860, width: '100%', marginBottom: 56 }}>
          {features.map(f => (
            <Card key={f.title} style={{ padding: 22, textAlign: 'left' }}>
              <div style={{ width: 34, height: 34, borderRadius: 8, background: f.col + '20', border: `1px solid ${f.col}30`, display: 'flex', alignItems: 'center', justifyContent: 'center', color: f.col, marginBottom: 14 }}>{f.icon}</div>
              <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 8 }}>{f.title}</div>
              <div style={{ color: C.t2, fontSize: 13, lineHeight: 1.6 }}>{f.desc}</div>
            </Card>
          ))}
        </div>

        <div style={{ maxWidth: 680, width: '100%' }}>
          <div style={{ fontSize: 11, color: C.t3, fontWeight: 600, letterSpacing: 1, marginBottom: 14 }}>SYSTEM ARCHITECTURE — 3 LAYERS</div>
          {layers.map(l => (
            <div key={l.n} style={{ display: 'flex', alignItems: 'flex-start', gap: 16, padding: '14px 20px', border: `1px solid ${C.b1}`, borderRadius: 9, background: C.s1, textAlign: 'left', marginBottom: 8 }}>
              <span style={{ fontSize: 22, fontWeight: 800, color: l.col, minWidth: 32, lineHeight: 1.2 }}>{l.n}</span>
              <div>
                <div style={{ fontWeight: 600, fontSize: 14 }}>{l.t}</div>
                <div style={{ color: C.t2, fontSize: 13, marginTop: 3, lineHeight: 1.5 }}>{l.d}</div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

// ── Sidebar ─────────────────────────────────────────────────
const Sidebar = ({ view, setView, srcs, gapCount, isLive, setIsLive }) => {
  const nav = [
    { id: 'dashboard', l: 'Dashboard', icon: <Home size={15} /> },
    { id: 'chat', l: 'Ask anything', icon: <MessageSquare size={15} /> },
    { id: 'sources', l: 'Data sources', icon: <Database size={15} /> },
    { id: 'gaps', l: 'Knowledge gaps', icon: <AlertTriangle size={15} />, badge: gapCount },
    { id: 'settings', l: 'Settings', icon: <Settings size={15} /> },
  ];
  return (
    <div style={{ width: 220, background: C.s1, borderRight: `1px solid ${C.b1}`, display: 'flex', flexDirection: 'column', height: '100vh', flexShrink: 0 }}>
      <div style={{ padding: '18px 16px', borderBottom: `1px solid ${C.b1}`, display: 'flex', alignItems: 'center', gap: 10 }}>
        <div style={{ width: 28, height: 28, borderRadius: 7, background: 'linear-gradient(135deg, #6366f1, #ec4899)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <Brain size={15} color="#fff" />
        </div>
        <div>
          <div style={{ fontWeight: 700, fontSize: 13, letterSpacing: '-0.3px' }}>Company Brain</div>
          <div style={{ fontSize: 10, color: C.t3 }}>AI knowledge agent</div>
        </div>
      </div>
      <div style={{ padding: '12px 14px', borderBottom: `1px solid ${C.b1}` }}>
        <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', background: C.bg, padding: '4px 6px', borderRadius: 8, border: `1px solid ${C.b1}` }}>
          <span style={{ flex: 1, textAlign: 'center', fontSize: 11, fontWeight: 600, color: !isLive ? C.pri : C.t3, cursor: 'pointer', padding: '4px 6px', borderRadius: 6, background: !isLive ? C.s1 : 'transparent', border: !isLive ? `1px solid ${C.b1}` : '1px solid transparent', transition: 'all 0.2s' }} onClick={() => setIsLive(false)}>Demo</span>
          <span style={{ flex: 1, textAlign: 'center', fontSize: 11, fontWeight: 600, color: isLive ? C.suc : C.t3, cursor: 'pointer', padding: '4px 6px', borderRadius: 6, background: isLive ? C.s1 : 'transparent', border: isLive ? `1px solid ${C.b1}` : '1px solid transparent', transition: 'all 0.2s', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: 4 }} onClick={() => setIsLive(true)}>Live <Dot on={isLive} /></span>
        </div>
      </div>
      <nav style={{ flex: 1, padding: '10px 8px' }}>
        {nav.map(n => {
          const active = view === n.id;
          return (
            <div key={n.id} onClick={() => setView(n.id)} style={{ display: 'flex', alignItems: 'center', gap: 9, padding: '8px 10px', borderRadius: 7, marginBottom: 2, cursor: 'pointer', background: active ? C.pri + '20' : 'transparent', color: active ? C.pri : C.t2, fontWeight: active ? 600 : 400, fontSize: 13 }}>
              {n.icon} {n.l}
              {n.badge > 0 && <span style={{ marginLeft: 'auto', fontSize: 10, fontWeight: 700, background: C.err, color: '#fff', padding: '1px 5px', borderRadius: 10 }}>{n.badge}</span>}
            </div>
          );
        })}
      </nav>
      <div style={{ padding: '12px 16px', borderTop: `1px solid ${C.b1}` }}>
        <div style={{ fontSize: 10, color: C.t3, fontWeight: 600, letterSpacing: 1, marginBottom: 10 }}>
          SOURCES ({srcs.filter(s => s.on).length}/{srcs.length})
        </div>
        {srcs.map(s => (
          <div key={s.id} style={{ display: 'flex', alignItems: 'center', gap: 7, marginBottom: 5, fontSize: 12 }}>
            <Dot on={s.on} />
            <span style={{ color: s.on ? C.t2 : C.t3 }}>{s.name}</span>
            {s.on && <span style={{ marginLeft: 'auto', fontSize: 10, color: C.t3 }}>{s.docs}</span>}
          </div>
        ))}
      </div>
    </div>
  );
};

// ── Dashboard ───────────────────────────────────────────────
const Dashboard = ({ srcs, gaps }) => {
  const totalDocs = srcs.reduce((a, s) => a + s.docs, 0);
  const stats = [
    { l: "Docs indexed", v: totalDocs.toString(), s: "+12 today", col: C.pri, icon: <FileText size={13} /> },
    { l: "Queries today", v: "61", s: "+35% vs yesterday", col: C.suc, icon: <Activity size={13} /> },
    { l: "Knowledge gaps", v: gaps.length.toString(), s: "Undocumented topics", col: C.err, icon: <AlertTriangle size={13} /> },
    { l: "Sources live", v: `${srcs.filter(s => s.on).length}/${srcs.length}`, s: "Slack + Drive pending", col: C.war, icon: <Database size={13} /> },
  ];
  const recent = [
    { q: "What is our leave policy?", dept: "hr", conf: 93, t: "2m ago" },
    { q: "How do we deploy to production?", dept: "engineering", conf: 84, t: "8m ago" },
    { q: "Q3 marketing budget allocation?", dept: "finance", conf: 8, t: "14m ago", gap: true },
    { q: "Engineering onboarding process?", dept: "hr", conf: 88, t: "31m ago" },
  ];
  return (
    <div style={{ padding: 26, overflowY: 'auto', height: '100%' }}>
      <div style={{ marginBottom: 22 }}>
        <h2 style={{ fontWeight: 700, fontSize: 20, margin: '0 0 4px' }}>Dashboard</h2>
        <p style={{ color: C.t2, fontSize: 13 }}>Your organisation's knowledge at a glance</p>
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 12, marginBottom: 20 }}>
        {stats.map(s => (
          <Card key={s.l} style={{ padding: 16 }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
              <div>
                <div style={{ fontSize: 11, color: C.t3, marginBottom: 8 }}>{s.l}</div>
                <div style={{ fontSize: 24, fontWeight: 700 }}>{s.v}</div>
                <div style={{ fontSize: 11, color: C.t3, marginTop: 4 }}>{s.s}</div>
              </div>
              <div style={{ width: 30, height: 30, borderRadius: 7, background: s.col + '20', display: 'flex', alignItems: 'center', justifyContent: 'center', color: s.col }}>{s.icon}</div>
            </div>
          </Card>
        ))}
      </div>
      <div style={{ display: 'grid', gridTemplateColumns: '2fr 1fr', gap: 12, marginBottom: 20 }}>
        <Card style={{ padding: 18 }}>
          <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 14 }}>Query volume (7 days)</div>
          <ResponsiveContainer width="100%" height={148}>
            <AreaChart data={TREND}>
              <defs>
                <linearGradient id="qg" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor={C.pri} stopOpacity={0.3} />
                  <stop offset="95%" stopColor={C.pri} stopOpacity={0} />
                </linearGradient>
              </defs>
              <XAxis dataKey="d" tick={{ fill: C.t3, fontSize: 11 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: C.t3, fontSize: 11 }} axisLine={false} tickLine={false} />
              <Tooltip contentStyle={{ background: C.s2, border: `1px solid ${C.b1}`, borderRadius: 6, color: C.t1, fontSize: 12 }} />
              <Area type="monotone" dataKey="q" stroke={C.pri} fill="url(#qg)" strokeWidth={2} />
            </AreaChart>
          </ResponsiveContainer>
        </Card>
        <Card style={{ padding: 18 }}>
          <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 14 }}>By department</div>
          <ResponsiveContainer width="100%" height={128}>
            <PieChart>
              <Pie data={DPIE} cx="50%" cy="50%" innerRadius={40} outerRadius={60} paddingAngle={3} dataKey="v">
                {DPIE.map((d, i) => <Cell key={i} fill={d.c} />)}
              </Pie>
              <Tooltip contentStyle={{ background: C.s2, border: `1px solid ${C.b1}`, borderRadius: 6, color: C.t1, fontSize: 12 }} />
            </PieChart>
          </ResponsiveContainer>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: 8, marginTop: 4 }}>
            {DPIE.map(d => (
              <div key={d.name} style={{ display: 'flex', alignItems: 'center', gap: 4, fontSize: 11 }}>
                <div style={{ width: 6, height: 6, borderRadius: '50%', background: d.c }} />
                <span style={{ color: C.t3 }}>{d.name}</span>
              </div>
            ))}
          </div>
        </Card>
      </div>
      <Card style={{ padding: 18 }}>
        <div style={{ fontWeight: 600, fontSize: 13, marginBottom: 14 }}>Recent queries</div>
        {recent.map((r, i) => {
          const info = di(r.dept);
          return (
            <div key={i} style={{ display: 'flex', alignItems: 'center', gap: 12, padding: '10px 0', borderBottom: i < recent.length - 1 ? `1px solid ${C.b1}` : 'none' }}>
              <div style={{ width: 7, height: 7, borderRadius: '50%', background: r.gap ? C.err : cc(r.conf), flexShrink: 0 }} />
              <span style={{ flex: 1, fontSize: 13 }}>{r.q}</span>
              <ConfBar score={r.conf} />
              <Badge label={info.l} color={info.c} />
              <span style={{ fontSize: 11, color: C.t3, whiteSpace: 'nowrap' }}>{r.t}</span>
            </div>
          );
        })}
      </Card>
    </div>
  );
};

// ── Chat ────────────────────────────────────────────────────
const ChatPage = ({ msgs, setMsgs, srcs, setGaps, isLive, fetchBackendData }) => {
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const endRef = useRef(null);
  const totalDocs = srcs.reduce((a, s) => a + s.docs, 0);
  const liveSrcs = srcs.filter(s => s.on).length;

  useEffect(() => { endRef.current?.scrollIntoView({ behavior: 'smooth' }); }, [msgs, loading]);

  const send = async (txt) => {
    const q = (txt || input).trim();
    if (!q || loading) return;
    setInput('');
    setMsgs(p => [...p, { role: 'user', id: Date.now(), text: q }]);
    setLoading(true);

    if (isLive) {
      try {
        const r = await api.query(q);
        const aiMsg = {
          role: 'ai',
          id: Date.now() + 1,
          text: r.answer,
          conf: r.confidence,
          dept: r.department,
          sources: r.sources,
          isGap: r.is_knowledge_gap
        };
        setMsgs(p => [...p, aiMsg]);
        if (r.is_knowledge_gap) {
          fetchBackendData();
        }
      } catch (e) {
        setMsgs(p => [...p, {
          role: 'ai',
          id: Date.now() + 1,
          text: `Error connecting to backend: ${e.message}`,
          conf: 0,
          dept: null,
          sources: [],
          isGap: false
        }]);
      } finally {
        setLoading(false);
      }
    } else {
      await new Promise(r => setTimeout(r, 1300 + Math.random() * 700));
      const res = generateAI(q);
      let aiMsg;
      if (res) {
        aiMsg = { role: 'ai', id: Date.now() + 1, text: res.text, conf: res.conf, dept: res.dept, sources: res.sources, isGap: false };
      } else {
        aiMsg = { role: 'ai', id: Date.now() + 1, text: `No documentation found for "${q}" across any connected source. This has been flagged as a knowledge gap.`, conf: Math.floor(Math.random() * 15) + 4, dept: detectDept(q) || 'general', sources: [], isGap: true };
        setGaps(p => {
          const ex = p.find(g => g.query.toLowerCase() === q.toLowerCase());
          if (ex) return p.map(g => g.query.toLowerCase() === q.toLowerCase() ? { ...g, count: g.count + 1 } : g);
          return [{ id: Date.now(), query: q, count: 1, dept: "General", date: "Today", sev: "med" }, ...p];
        });
      }
      setMsgs(p => [...p, aiMsg]);
      setLoading(false);
    }
  };

  const SGGS = ["What is our leave policy?", "How do we deploy to production?", "What's our Q3 roadmap?", "How do we onboard engineers?"];

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100%' }}>
      <div style={{ padding: '14px 22px', borderBottom: `1px solid ${C.b1}`, display: 'flex', alignItems: 'center', gap: 10, flexShrink: 0 }}>
        <MessageSquare size={15} color={C.pri} />
        <span style={{ fontWeight: 600, fontSize: 14 }}>Ask anything</span>
        <span style={{ fontSize: 11, color: C.t3, background: C.b1, padding: '1px 7px', borderRadius: 4 }}>{totalDocs} docs indexed</span>
        <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 6, fontSize: 12, color: C.suc }}>
          <Dot on={true} /> Dept routing active
        </div>
      </div>

      <div style={{ flex: 1, overflowY: 'auto', padding: '20px 22px' }}>
        {msgs.length === 0 && (
          <div style={{ textAlign: 'center', marginTop: 80 }}>
            <div style={{ width: 50, height: 50, borderRadius: 14, margin: '0 auto 16px', background: 'linear-gradient(135deg, #6366f1, #ec4899)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
              <Brain size={24} color="#fff" />
            </div>
            <h3 style={{ fontWeight: 600, margin: '0 0 8px' }}>What do you want to know?</h3>
            <p style={{ color: C.t2, fontSize: 13, marginBottom: 24 }}>Ask about policies, code architecture, team processes, or anything else.</p>
            <div style={{ display: 'flex', gap: 8, justifyContent: 'center', flexWrap: 'wrap' }}>
              {SGGS.map(s => (
                <button key={s} onClick={() => send(s)} style={{ padding: '7px 14px', border: `1px solid ${C.b1}`, borderRadius: 7, background: C.s2, color: C.t2, cursor: 'pointer', fontSize: 12, fontFamily: 'inherit' }}>{s}</button>
              ))}
            </div>
          </div>
        )}

        {msgs.map(msg => (
          <div key={msg.id} style={{ marginBottom: 18, display: 'flex', justifyContent: msg.role === 'user' ? 'flex-end' : 'flex-start' }}>
            {msg.role === 'user' ? (
              <div style={{ maxWidth: '72%', background: C.pri, color: '#fff', padding: '11px 16px', borderRadius: '12px 12px 3px 12px', fontSize: 14, lineHeight: 1.65 }}>{msg.text}</div>
            ) : (
              <div style={{ maxWidth: '88%', display: 'flex', flexDirection: 'column', gap: 8 }}>
                {msg.isGap && (
                  <div style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '7px 12px', background: C.err + '18', border: `1px solid ${C.err}40`, borderRadius: 7, fontSize: 12, color: C.err }}>
                    <AlertTriangle size={12} /> Knowledge gap detected — logged to dashboard
                  </div>
                )}
                <Card style={{ padding: 16 }}>
                  <p style={{ margin: '0 0 14px', fontSize: 14, lineHeight: 1.75, color: C.t1 }}>{msg.text}</p>
                  <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: msg.sources?.length ? 12 : 0 }}>
                    <span style={{ fontSize: 10, color: C.t3, whiteSpace: 'nowrap', fontWeight: 600, letterSpacing: 0.5 }}>CONFIDENCE</span>
                    <ConfBar score={msg.conf} />
                    <Badge label={di(msg.dept).l} color={di(msg.dept).c} />
                  </div>
                  {msg.sources?.length > 0 && (
                    <div style={{ borderTop: `1px solid ${C.b1}`, paddingTop: 12 }}>
                      <div style={{ fontSize: 10, color: C.t3, marginBottom: 8, fontWeight: 600, letterSpacing: 0.5 }}>SOURCES</div>
                      {msg.sources.map((s, si) => {
                        const p = pi(s.platform);
                        return (
                          <div key={si} style={{ display: 'flex', alignItems: 'center', gap: 8, padding: '6px 10px', background: C.s2, borderRadius: 6, fontSize: 12, marginBottom: 4 }}>
                            <div style={{ width: 18, height: 18, borderRadius: 3, background: p.bg, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 8, fontWeight: 800, color: '#fff', flexShrink: 0 }}>{p.s}</div>
                            <span style={{ flex: 1, color: C.t1 }}>{s.name}</span>
                            <span style={{ color: C.t3 }}>{s.page}</span>
                            <span style={{ color: C.t3, fontSize: 10 }}>Updated {s.updated}</span>
                          </div>
                        );
                      })}
                    </div>
                  )}
                </Card>
              </div>
            )}
          </div>
        ))}

        {loading && (
          <div style={{ display: 'flex', gap: 10, alignItems: 'center', padding: '11px 14px', background: C.s1, border: `1px solid ${C.b1}`, borderRadius: 10, width: 'fit-content' }}>
            <Spin />
            <span style={{ fontSize: 13, color: C.t2 }}>Searching {liveSrcs} sources…</span>
          </div>
        )}
        <div ref={endRef} />
      </div>

      <div style={{ padding: '14px 22px', borderTop: `1px solid ${C.b1}`, flexShrink: 0 }}>
        <div style={{ display: 'flex', gap: 10 }}>
          <div style={{ flex: 1, background: C.s2, border: `1px solid ${C.b1}`, borderRadius: 10, padding: '10px 14px' }}>
            <input value={input} onChange={e => setInput(e.target.value)} onKeyDown={e => e.key === 'Enter' && !e.shiftKey && send()} placeholder="Ask about policies, architecture, processes…" style={{ width: '100%', background: 'transparent', border: 'none', outline: 'none', color: C.t1, fontSize: 14, fontFamily: 'inherit' }} />
          </div>
          <Btn onClick={() => send()} disabled={!input.trim() || loading} style={{ height: 44, padding: '0 16px' }}>
            <Send size={15} />
          </Btn>
        </div>
        <div style={{ fontSize: 11, color: C.t3, marginTop: 7, textAlign: 'center' }}>
          Department routing active · Searching Notion, GitHub, PDFs + more
        </div>
      </div>
    </div>
  );
};

// ── Sources ─────────────────────────────────────────────────
const SourcesPage = ({ srcs, setSrcs, isLive, fetchBackendData }) => {
  const [uploading, setUploading] = useState(false);
  const [done, setDone] = useState(false);
  const fileInputRef = useRef(null);

  const connect = (id) => setSrcs(p => p.map(s => s.id === id ? { ...s, on: true, docs: 15 + Math.floor(Math.random() * 30), sync: 'Just now' } : s));
  const disconnect = (id) => setSrcs(p => p.map(s => s.id === id ? { ...s, on: false, docs: 0, sync: null } : s));

  const handleConnect = async (id) => {
    if (!isLive) {
      connect(id);
      return;
    }
    if (id === 'github') {
      const repo = prompt("Enter GitHub repository (format: owner/repo, e.g. octocat/Hello-World):", "octocat/Hello-World");
      if (!repo) return;
      try {
        alert("Starting GitHub ingest. This might take a moment...");
        await api.ingestGithub(repo);
        alert("GitHub repository ingested successfully!");
        await fetchBackendData();
      } catch (err) {
        alert(`Failed to ingest GitHub repository: ${err.message}`);
      }
    } else if (id === 'notion') {
      const pageId = prompt("Enter Notion Page ID (leave blank to search all shared pages):", "");
      if (pageId === null) return;
      try {
        alert("Starting Notion ingest...");
        await api.ingestNotion(pageId || null);
        alert("Notion page(s) ingested successfully!");
        await fetchBackendData();
      } catch (err) {
        alert(`Failed to ingest Notion: ${err.message}`);
      }
    } else if (id === 'slack') {
      const channelId = prompt("Enter Slack Channel ID:", "");
      if (!channelId) return;
      try {
        alert("Starting Slack ingest...");
        await api.ingestSlack(channelId);
        alert("Slack channel ingested successfully!");
        await fetchBackendData();
      } catch (err) {
        alert(`Failed to ingest Slack: ${err.message}`);
      }
    }
  };

  const handleFileChange = async (e) => {
    const file = e.target.files[0];
    if (!file) return;
    setUploading(true);
    try {
      if (isLive) {
        await api.ingestPdf(file, "general");
        await fetchBackendData();
      } else {
        await new Promise(r => setTimeout(r, 2100));
        setSrcs(p => p.map(s => s.id === 'pdf' ? { ...s, docs: s.docs + 1 } : s));
      }
      setDone(true);
      setTimeout(() => setDone(false), 3000);
    } catch (err) {
      alert(`Upload failed: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };

  const pdf = srcs.find(s => s.id === 'pdf');
  const rest = srcs.filter(s => s.id !== 'pdf');

  return (
    <div style={{ padding: 26, overflowY: 'auto', height: '100%' }}>
      <div style={{ marginBottom: 22 }}>
        <h2 style={{ fontWeight: 700, fontSize: 20, margin: '0 0 4px' }}>Data sources</h2>
        <p style={{ color: C.t2, fontSize: 13 }}>Connect platforms to index your company's knowledge</p>
      </div>

      <Card style={{ padding: 20, marginBottom: 14 }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
          <div style={{ width: 34, height: 34, borderRadius: 8, background: C.err + '20', display: 'flex', alignItems: 'center', justifyContent: 'center', color: C.err }}>
            <FileText size={17} />
          </div>
          <div>
            <div style={{ fontWeight: 600, fontSize: 14 }}>PDF documents</div>
            <div style={{ fontSize: 12, color: C.t3 }}>{pdf?.docs} files indexed · Synced {pdf?.sync}</div>
          </div>
          <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 6 }}>
            <Dot on={true} /><span style={{ fontSize: 12, color: C.suc }}>Active</span>
          </div>
        </div>
        <div onClick={() => fileInputRef.current?.click()} style={{ border: `2px dashed ${uploading ? C.pri : C.b2}`, borderRadius: 8, padding: 24, textAlign: 'center', cursor: 'pointer', background: uploading ? C.pri + '08' : 'transparent' }}>
          <input type="file" ref={fileInputRef} accept="application/pdf" style={{ display: 'none' }} onChange={handleFileChange} />
          {done ? (
            <div style={{ color: C.suc, display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 6 }}>
              <CheckCircle2 size={22} />
              <span style={{ fontSize: 13, fontWeight: 500 }}>Document indexed successfully</span>
            </div>
          ) : uploading ? (
            <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', gap: 8 }}>
              <Spin size={18} /><span style={{ fontSize: 13, color: C.t2 }}>Parsing and indexing…</span>
            </div>
          ) : (
            <div>
              <Upload size={20} color={C.t3} style={{ margin: '0 auto 8px', display: 'block' }} />
              <div style={{ fontSize: 14, color: C.t2 }}>Click to upload a PDF</div>
              <div style={{ fontSize: 12, color: C.t3, marginTop: 4 }}>Parsed with PyMuPDF · 500-token chunks · Auto-indexed</div>
            </div>
          )}
        </div>
      </Card>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(2, 1fr)', gap: 12 }}>
        {rest.map(s => (
          <Card key={s.id} style={{ padding: 18 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 16 }}>
              <div style={{ width: 34, height: 34, borderRadius: 8, background: s.on ? C.b2 : C.b1, display: 'flex', alignItems: 'center', justifyContent: 'center', fontWeight: 800, fontSize: 11, color: s.on ? s.col : C.t3 }}>{s.sym}</div>
              <div>
                <div style={{ fontWeight: 600, fontSize: 14 }}>{s.name}</div>
                <div style={{ fontSize: 12, color: C.t3 }}>{s.on ? `${s.docs} docs · ${s.sync}` : 'Not connected'}</div>
              </div>
              <div style={{ marginLeft: 'auto', display: 'flex', alignItems: 'center', gap: 6 }}>
                <Dot on={s.on} /><span style={{ fontSize: 12, color: s.on ? C.suc : C.t3 }}>{s.on ? 'Active' : 'Inactive'}</span>
              </div>
            </div>
            {s.on ? (
              <div style={{ display: 'flex', gap: 8 }}>
                <Btn variant="ghost" sm style={{ flex: 1, justifyContent: 'center' }}><RefreshCw size={12} /> Sync now</Btn>
                <Btn variant="danger" sm onClick={() => disconnect(s.id)}>Disconnect</Btn>
              </div>
            ) : (
              <Btn onClick={() => handleConnect(s.id)} style={{ width: '100%', justifyContent: 'center' }}>
                <Plus size={14} /> Connect {s.name}
              </Btn>
            )}
          </Card>
        ))}
      </div>
    </div>
  );
};

// ── Gaps ────────────────────────────────────────────────────
const GapsPage = ({ gaps, setGaps, isLive, fetchBackendData }) => {
  const [filter, setFilter] = useState('all');
  const filtered = filter === 'all' ? gaps : gaps.filter(g => g.sev === filter);
  const dismiss = (id) => setGaps(p => p.filter(g => g.id !== id));

  const handleDismiss = async (id) => {
    if (isLive) {
      try {
        await api.deleteGap(id);
        await fetchBackendData();
      } catch (err) {
        alert(`Failed to dismiss gap: ${err.message}`);
      }
    } else {
      dismiss(id);
    }
  };

  return (
    <div style={{ padding: 26, overflowY: 'auto', height: '100%' }}>
      <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', marginBottom: 22 }}>
        <div>
          <h2 style={{ fontWeight: 700, fontSize: 20, margin: '0 0 4px' }}>Knowledge gaps</h2>
          <p style={{ color: C.t2, fontSize: 13 }}>{gaps.length} undocumented topics · {gaps.reduce((a, g) => a + g.count, 0)} total failed queries</p>
        </div>
        <Btn variant="ghost" sm>Export CSV</Btn>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(3, 1fr)', gap: 12, marginBottom: 20 }}>
        {[['high', 'High priority', C.err], ['med', 'Medium priority', C.war], ['low', 'Low priority', C.suc]].map(([sev, label, col]) => (
          <Card key={sev} style={{ padding: 16, cursor: 'pointer', border: filter === sev ? `1px solid ${col}50` : `1px solid ${C.b1}` }} onClick={() => setFilter(filter === sev ? 'all' : sev)}>
            <div style={{ fontSize: 28, fontWeight: 700, color: col }}>{gaps.filter(g => g.sev === sev).length}</div>
            <div style={{ fontSize: 12, color: C.t3, marginTop: 4 }}>{label}</div>
          </Card>
        ))}
      </div>

      <div style={{ display: 'flex', gap: 8, marginBottom: 14 }}>
        {['all', 'high', 'med', 'low'].map(f => (
          <button key={f} onClick={() => setFilter(f)} style={{ padding: '5px 14px', borderRadius: 6, fontSize: 12, cursor: 'pointer', background: filter === f ? C.pri : 'transparent', color: filter === f ? '#fff' : C.t2, border: `1px solid ${filter === f ? C.pri : C.b1}`, fontFamily: 'inherit' }}>
            {f === 'all' ? 'All gaps' : f}
          </button>
        ))}
      </div>

      <Card>
        <div style={{ display: 'grid', gridTemplateColumns: '1fr auto auto auto auto', gap: 12, padding: '10px 16px', borderBottom: `1px solid ${C.b1}`, fontSize: 10, fontWeight: 600, color: C.t3, letterSpacing: 0.5 }}>
          <span>QUESTION</span><span>DEPT</span><span>HITS</span><span>DATE</span><span />
        </div>
        {filtered.length === 0 ? (
          <div style={{ padding: 40, textAlign: 'center', color: C.t3, fontSize: 13 }}>No gaps in this category</div>
        ) : filtered.map((g, i) => {
          const info = di(g.dept.toLowerCase());
          return (
            <div key={g.id} style={{ display: 'grid', gridTemplateColumns: '1fr auto auto auto auto', gap: 12, padding: '13px 16px', alignItems: 'center', borderBottom: i < filtered.length - 1 ? `1px solid ${C.b1}` : 'none' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <div style={{ width: 6, height: 6, borderRadius: '50%', background: sevc[g.sev], flexShrink: 0 }} />
                <span style={{ fontSize: 13 }}>{g.query}</span>
              </div>
              <Badge label={g.dept} color={info.c} />
              <span style={{ fontSize: 13, fontWeight: 600, textAlign: 'center', color: g.count >= 5 ? C.err : C.t2 }}>{g.count}×</span>
              <span style={{ fontSize: 12, color: C.t3 }}>{g.date}</span>
              <div style={{ display: 'flex', gap: 6 }}>
                <Btn variant="success" sm onClick={() => handleDismiss(g.id)}>Add docs</Btn>
                <button onClick={() => handleDismiss(g.id)} style={{ background: 'transparent', border: 'none', cursor: 'pointer', color: C.t3, padding: 4, display: 'flex', alignItems: 'center', fontFamily: 'inherit' }}><X size={14} /></button>
              </div>
            </div>
          );
        })}
      </Card>
    </div>
  );
};

// ── Settings ────────────────────────────────────────────────
const SettingsPage = () => {
  const [showKey, setShowKey] = useState(false);
  const [saved, setSaved] = useState(false);
  const save = () => { setSaved(true); setTimeout(() => setSaved(false), 2500); };
  const secs = [
    { title: "API configuration", fields: [
      { l: "OpenAI API key", t: "password", ph: "sk-••••••••••••••••••" },
      { l: "Model", t: "select", opts: ["gpt-4o-mini (recommended)", "gpt-4o", "gpt-3.5-turbo"] },
    ]},
    { title: "Ingestion settings", fields: [
      { l: "Chunk size (tokens)", t: "number", ph: "500" },
      { l: "Chunk overlap (tokens)", t: "number", ph: "50" },
      { l: "Sync interval", t: "select", opts: ["Every 15 minutes", "Every hour", "Manual only"] },
    ]},
    { title: "Department routing keywords", fields: [
      { l: "HR", t: "text", ph: "leave, vacation, policy, salary, benefits…" },
      { l: "Engineering", t: "text", ph: "api, deploy, code, bug, architecture…" },
      { l: "Finance", t: "text", ph: "budget, invoice, revenue, expense…" },
      { l: "Product", t: "text", ph: "roadmap, feature, sprint, backlog…" },
    ]},
  ];
  return (
    <div style={{ padding: 26, overflowY: 'auto', height: '100%', maxWidth: 620 }}>
      <h2 style={{ fontWeight: 700, fontSize: 20, margin: '0 0 4px' }}>Settings</h2>
      <p style={{ color: C.t2, fontSize: 13, marginBottom: 24 }}>Configure your AI knowledge agent</p>
      {secs.map(sec => (
        <Card key={sec.title} style={{ padding: 20, marginBottom: 12 }}>
          <div style={{ fontWeight: 600, fontSize: 14, marginBottom: 16 }}>{sec.title}</div>
          {sec.fields.map(f => (
            <div key={f.l} style={{ marginBottom: 14 }}>
              <label style={{ display: 'block', fontSize: 12, color: C.t2, marginBottom: 5 }}>{f.l}</label>
              {f.t === 'select' ? (
                <select defaultValue={f.opts[0]} style={{ width: '100%', padding: '8px 12px', background: C.s2, border: `1px solid ${C.b1}`, borderRadius: 7, color: C.t1, fontSize: 13, outline: 'none', fontFamily: 'inherit' }}>
                  {f.opts.map(o => <option key={o}>{o}</option>)}
                </select>
              ) : (
                <div style={{ display: 'flex', gap: 8 }}>
                  <input type={f.t === 'password' && !showKey ? 'password' : 'text'} placeholder={f.ph} style={{ flex: 1, padding: '8px 12px', background: C.s2, border: `1px solid ${C.b1}`, borderRadius: 7, color: C.t1, fontSize: 13, outline: 'none', fontFamily: 'inherit' }} />
                  {f.t === 'password' && (
                    <button onClick={() => setShowKey(!showKey)} style={{ background: 'transparent', border: `1px solid ${C.b1}`, borderRadius: 7, cursor: 'pointer', color: C.t3, padding: '0 10px', display: 'flex', alignItems: 'center', fontFamily: 'inherit' }}>
                      {showKey ? <EyeOff size={15} /> : <Eye size={15} />}
                    </button>
                  )}
                </div>
              )}
            </div>
          ))}
        </Card>
      ))}
      <Btn onClick={save} style={{ padding: '10px 24px' }}>
        {saved ? <><CheckCircle2 size={14} /> Saved!</> : 'Save settings'}
      </Btn>
    </div>
  );
};

// ── App ─────────────────────────────────────────────────────
const Shell = () => {
  const [view, setView] = useState('dashboard');
  const [msgs, setMsgs] = useState(INIT_MSGS);
  const [srcs, setSrcs] = useState(INIT_SRCS);
  const [gaps, setGaps] = useState(INIT_GAPS);
  const [isLive, setIsLive] = useState(true);

  const mapGap = (g) => ({
    id: g.id,
    query: g.query,
    count: g.count,
    dept: g.department,
    date: g.date,
    sev: g.severity
  });

  const fetchBackendData = async () => {
    try {
      const h = await api.health();
      const g = await api.gaps();
      setGaps(g.gaps.map(mapGap));
      setSrcs(p => p.map(s => {
        if (s.id === 'gdrive') return s;
        const isConnected = h.connectors[s.id];
        let docCount = s.docs;
        if (s.id === 'pdf') {
          docCount = h.total_documents;
        }
        return {
          ...s,
          on: !!isConnected,
          docs: isConnected ? docCount : 0,
          sync: isConnected ? 'Just now' : null
        };
      }));
    } catch (err) {
      console.error("Failed to fetch live data:", err);
    }
  };

  useEffect(() => {
    // Check health once on mount to determine live mode capability
    api.health()
      .then(() => setIsLive(true))
      .catch(() => setIsLive(false));
  }, []);

  useEffect(() => {
    if (isLive) {
      fetchBackendData();
      const interval = setInterval(fetchBackendData, 10000);
      return () => clearInterval(interval);
    } else {
      setMsgs(INIT_MSGS);
      setSrcs(INIT_SRCS);
      setGaps(INIT_GAPS);
    }
  }, [isLive]);

  const pages = {
    dashboard: <Dashboard srcs={srcs} gaps={gaps} />,
    chat: <ChatPage msgs={msgs} setMsgs={setMsgs} srcs={srcs} setGaps={setGaps} isLive={isLive} fetchBackendData={fetchBackendData} />,
    sources: <SourcesPage srcs={srcs} setSrcs={setSrcs} isLive={isLive} fetchBackendData={fetchBackendData} />,
    gaps: <GapsPage gaps={gaps} setGaps={setGaps} isLive={isLive} fetchBackendData={fetchBackendData} />,
    settings: <SettingsPage />,
  };
  return (
    <div style={{ display: 'flex', height: '100vh', background: C.bg, color: C.t1, fontFamily: 'system-ui, -apple-system, sans-serif' }}>
      <Sidebar view={view} setView={setView} srcs={srcs} gapCount={gaps.length} isLive={isLive} setIsLive={setIsLive} />
      <main style={{ flex: 1, overflow: 'hidden', display: 'flex', flexDirection: 'column' }}>{pages[view]}</main>
    </div>
  );
};

export default function App() {
  const [screen, setScreen] = useState('landing');
  return (
    <>
      <style>{`
        * { box-sizing: border-box; margin: 0; padding: 0; }
        @keyframes spin { to { transform: rotate(360deg); } }
        ::-webkit-scrollbar { width: 4px; }
        ::-webkit-scrollbar-thumb { background: #27272a; border-radius: 2px; }
        input, select, button { font-family: inherit; }
        input::placeholder { color: #52525b; }
        select option { background: #18181b; color: #f4f4f5; }
      `}</style>
      {screen === 'landing' ? <Landing onLaunch={() => setScreen('app')} /> : <Shell />}
    </>
  );
}
