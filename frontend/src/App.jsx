import React, { useEffect, useState, useCallback } from 'react'
import { api } from './lib/api.js'

const money = v => (v == null ? '—' : `$${Number(v).toLocaleString()}`)
const pct = v => (v == null ? '—' : `${v}%`)

/* ── KPI cards ───────────────────────────────────────────── */
function Cards({ items, compact }) {
  return (
    <div className={`kpi-strip ${compact ? 'compact' : ''}`}>
      {items.map(k => (
        <div key={k.metric} className={`kpi ${k.status}`}>
          <div className="label">{k.metric}</div>
          <div className="value">
            {k.metric.includes('Savings') || k.metric.includes('Spend') || k.metric.includes('Impact')
              ? money(k.value) : k.value}
          </div>
          {(k.target || k.note) && (
            <div className="target">
              {k.note ? k.note : null}
              {k.note && k.target ? ' · ' : ''}
              {k.target ? `target: ${k.target}` : ''}
            </div>
          )}
        </div>
      ))}
    </div>
  )
}


/* ── Executive metrics bar chart (mirrors her Excel chart) ── */
function ExecChart({ items }) {
  if (!items.length) return null
  const max = Math.max(...items.map(k => Number(k.value) || 0), 1)
  const W = 1100, H = 240, pad = { t: 16, b: 56, l: 8, r: 8 }
  const bw = (W - pad.l - pad.r) / items.length
  const color = { green: 'var(--green)', yellow: 'var(--yellow)', red: 'var(--red)', gray: 'var(--gray)' }
  return (
    <div className="panel chartpanel">
      <div className="panel-head"><h2>Dashboard Workflow Metrics</h2></div>
      <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label="Executive workflow metrics">
        {[0.25, 0.5, 0.75, 1].map(f => (
          <line key={f} x1={pad.l} x2={W - pad.r}
            y1={pad.t + (1 - f) * (H - pad.t - pad.b)} y2={pad.t + (1 - f) * (H - pad.t - pad.b)}
            stroke="var(--line)" strokeWidth="1" />
        ))}
        {items.map((k, i) => {
          const v = Number(k.value) || 0
          const h = (v / max) * (H - pad.t - pad.b)
          const x = pad.l + i * bw + bw * 0.22
          return (
            <g key={k.metric}>
              <rect x={x} y={H - pad.b - h} width={bw * 0.56} height={Math.max(h, 2)}
                rx="3" fill={color[k.status] || 'var(--accent)'} />
              <text x={x + bw * 0.28} y={H - pad.b - h - 6} textAnchor="middle"
                fill="var(--text)" fontSize="13" fontFamily="IBM Plex Mono"
                fontWeight="600">{k.metric.includes('Savings') ? `$${v.toLocaleString()}` : v}</text>
              <text x={x + bw * 0.28} y={H - pad.b + 16} textAnchor="middle"
                fill="var(--muted)" fontSize="10.5">
                {k.metric.split(' ').slice(0, 3).join(' ')}
              </text>
              <text x={x + bw * 0.28} y={H - pad.b + 30} textAnchor="middle"
                fill="var(--muted)" fontSize="10.5">
                {k.metric.split(' ').slice(3).join(' ')}
              </text>
              <text x={x + bw * 0.28} y={H - pad.b + 46} textAnchor="middle"
                fill="var(--gray)" fontSize="10" fontFamily="IBM Plex Mono">
                {k.target ? `target ${k.target}` : ''}
              </text>
            </g>
          )
        })}
      </svg>
    </div>
  )
}

function Section({ title, children, count }) {
  return (
    <section className="section">
      <div className="section-head">
        <h2>{title}</h2>
        {count != null && <span className="count">{count}</span>}
      </div>
      {children}
    </section>
  )
}

/* ── Alerts feed ─────────────────────────────────────────── */
function AlertsFeed({ alerts }) {
  const reds = alerts.filter(a => a.severity === 'red').length
  return (
    <div className="panel">
      <div className="panel-head">
        <h2>Rule Alerts</h2>
        <span className="count">{alerts.length} open · {reds} red</span>
      </div>
      <div className="alerts">
        {alerts.length === 0 && <div className="loading">No open alerts. All thresholds clear.</div>}
        {alerts.map(a => (
          <div key={a.id} className={`alert ${a.severity}`}>
            <div className="bar" />
            <div>
              <div className="id">{a.asset_id} <span className="rulename">{a.rule_name}</span></div>
              <div className="msg">{a.message}</div>
              <div className="meta">{a.field} · owner: <b>{a.owner}</b></div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}


/* ── AI Recommendations (Gemini/Mistral via provider layer) ── */
function AIRecommendations({ recs, onGenerate, busy, error }) {
  return (
    <div className="panel">
      <div className="panel-head">
        <h2>AI Recommendations</h2>
        <span className="count">
          {recs.length ? `${recs.length} · ${recs[0].provider}/${recs[0].model}` : 'none yet'}
        </span>
        <button className="genbtn" onClick={onGenerate} disabled={busy}>
          {busy ? 'Analyzing…' : 'Generate'}
        </button>
      </div>
      {error && <div className="error">{error}</div>}
      <div className="alerts">
        {recs.length === 0 && !error &&
          <div className="loading">Click Generate — Rhea analyzes current alerts and writes recommendations.</div>}
        {recs.map(r => (
          <div key={r.id} className={`alert ${r.severity}`}>
            <div className="bar" />
            <div>
              <div className="id">{r.title}</div>
              <div className="msg">{r.recommendation}</div>
              <div className="meta">
                assets: <b>{r.asset_ids.join(', ')}</b> · {r.category}
                {r.rationale ? <> · {r.rationale}</> : null}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  )
}


/* ── Ask Rhea — conversational Q&A ───────────────────────── */
function ChatPanel() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState(false)

  const send = async () => {
    const q = input.trim()
    if (!q || busy) return
    setInput('')
    setMessages(m => [...m, { role: 'user', text: q }])
    setBusy(true)
    try {
      const r = await fetch('/api/chat', {
        method: 'POST', headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }),
      })
      const d = await r.json()
      if (!r.ok) throw new Error(d.detail || `HTTP ${r.status}`)
      setMessages(m => [...m, { role: 'rhea', text: d.answer, sources: d.sources }])
    } catch (e) {
      setMessages(m => [...m, { role: 'rhea', text: `Error: ${e.message}`, error: true }])
    } finally { setBusy(false) }
  }

  return (
    <div className="panel">
      <div className="panel-head"><h2>Ask Tenet</h2>
        <span className="count">live data Q&A</span></div>
      <div className="chatlog">
        {messages.length === 0 &&
          <div className="loading">Try: “What is the power status of PWR-014?” or
            “Should we move power from PWR-014 to Site C?”</div>}
        {messages.map((m, i) => (
          <div key={i} className={`chatmsg ${m.role} ${m.error ? 'iserror' : ''}`}>
            <div className="who">{m.role === 'user' ? 'You' : 'Tenet'}</div>
            <div className="text">{m.text}</div>
            {m.sources?.length > 0 && (
              <div className="srcs">
                sources: {m.sources.map((s, j) =>
                  <span key={j} className="pill dim">{s.id}</span>)}
              </div>
            )}
          </div>
        ))}
        {busy && <div className="chatmsg rhea"><div className="who">Tenet</div>
          <div className="text dim">analyzing…</div></div>}
      </div>
      <div className="chatbar">
        <input value={input} onChange={e => setInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && send()}
          placeholder="Ask about any asset, KPI, or rule…" />
        <button className="genbtn" onClick={send} disabled={busy}>Send</button>
      </div>
    </div>
  )
}

/* ── Action Register ─────────────────────────────────────── */
function ActionRegister({ actions }) {
  return (
    <div className="panel">
      <div className="panel-head"><h2>Action Register</h2>
        <span className="count">{actions.length} actions</span></div>
      <div className="tablewrap">
        <table>
          <thead><tr>
            <th>ID</th><th>Source KPI</th><th>Level</th><th>Issue</th>
            <th>Owner</th><th>Due</th><th>Priority</th><th>Status</th><th>Savings</th>
          </tr></thead>
          <tbody>
            {actions.map(a => (
              <tr key={a.action_id}>
                <td className="mono">{a.action_id}</td>
                <td>{a.source_kpi}</td>
                <td><span className={`pill ${a.alert_level === 'Red' ? 'bad' : a.alert_level === 'Yellow' ? 'warn' : 'ok'}`}>{a.alert_level}</span></td>
                <td className="wrap">{a.issue}</td>
                <td>{a.owner}</td>
                <td className="mono">{a.due_date}</td>
                <td>{a.priority}</td>
                <td>{a.status}</td>
                <td className="mono">{money(a.savings_estimate)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

/* ── Recommendations ─────────────────────────────────────── */
function Recommendations({ recs }) {
  return (
    <div className="panel">
      <div className="panel-head"><h2>Recommendations</h2>
        <span className="count">{recs.length} open</span></div>
      <div className="tablewrap">
        <table>
          <thead><tr>
            <th>ID</th><th>Category</th><th>Finding</th><th>Priority</th>
            <th>Annual Savings</th><th>Net Y1</th><th>Conf.</th><th>Owner</th><th>Status</th>
          </tr></thead>
          <tbody>
            {recs.map(r => (
              <tr key={r.rec_id}>
                <td className="mono">{r.rec_id}</td>
                <td>{r.category}</td>
                <td className="wrap">{r.finding}</td>
                <td>{r.priority}</td>
                <td className="mono">{money(r.estimated_annual_savings)}</td>
                <td className="mono">{money(r.net_year_1_impact)}</td>
                <td className="mono">{pct(r.confidence)}</td>
                <td>{r.owner}</td>
                <td>{r.status}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}



/* ── Region breakdown ────────────────────────────────────── */
function Regions({ regions }) {
  return (
    <div className="panel">
      <div className="panel-head"><h2>Regions</h2></div>
      <div className="tablewrap">
        <table>
          <thead><tr><th>Region</th><th>Vehicles</th><th>Avg Efficiency</th></tr></thead>
          <tbody>
            {regions.map(r => (
              <tr key={r.region}>
                <td>{r.region}</td>
                <td className="mono">{r.vehicles}</td>
                <td className="mono">{r.avg_efficiency}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  )
}

/* ── Asset tables (tabs) ─────────────────────────────────── */
function healthPill(value, goodAbove, warnAbove) {
  if (value == null) return <span className="pill dim">—</span>
  const cls = value >= goodAbove ? 'ok' : value >= warnAbove ? 'warn' : 'bad'
  return <span className={`pill ${cls}`}>{value}%</span>
}

function statusPill(s) {
  const bad = ['Maintenance', 'Out of Service', 'Needs Repair']
  const warn = ['Standby', 'In Transit', 'On Hold', 'Reserved']
  const cls = bad.includes(s) ? 'bad' : warn.includes(s) ? 'warn' : 'ok'
  return <span className={`pill ${cls}`}>{s || '—'}</span>
}

const TABS = {
  vehicles: {
    label: 'Vehicles', fetch: api.vehicles,
    cols: ['ID', 'Type', 'Location', 'Status', 'Telematics', 'Utilization', 'Maint. Risk', 'Next Service', 'Efficiency'],
    row: v => (
      <tr key={v.vehicle_id}>
        <td className="mono">{v.vehicle_id}</td><td>{v.vehicle_type}</td>
        <td>{v.current_location}</td><td>{statusPill(v.status)}</td>
        <td>{healthPill(v.telematics_health, 85, 70)}</td>
        <td>{healthPill(v.utilization, 70, 50)}</td>
        <td><span className={`pill ${v.maintenance_risk === 'High' ? 'bad' : 'ok'}`}>{v.maintenance_risk}</span></td>
        <td className="mono">{(v.next_service_due || '').slice(0, 10)}</td>
        <td className="mono">{v.efficiency_score}</td>
      </tr>
    ),
  },
  power: {
    label: 'Power', fetch: api.power,
    cols: ['ID', 'Type', 'kW', 'Location', 'Status', 'Level', 'Readiness', 'Risk'],
    row: p => (
      <tr key={p.asset_id}>
        <td className="mono">{p.asset_id}</td><td>{p.power_type}</td>
        <td className="mono">{p.capacity_kw}</td><td>{p.current_location}</td>
        <td>{statusPill(p.status)}</td>
        <td>{healthPill(p.level_pct, 60, 45)}</td>
        <td>{healthPill(p.readiness_pct, 80, 65)}</td>
        <td><span className={`pill ${p.risk_level === 'High' ? 'bad' : 'ok'}`}>{p.risk_level}</span></td>
      </tr>
    ),
  },
  water: {
    label: 'Water', fetch: api.water,
    cols: ['ID', 'Type', 'Gal', 'Location', 'Status', 'Quality', 'Fill', 'Next Sanitization', 'Risk'],
    row: w => (
      <tr key={w.asset_id}>
        <td className="mono">{w.asset_id}</td><td>{w.asset_type}</td>
        <td className="mono">{w.capacity_gal}</td><td>{w.current_location}</td>
        <td>{statusPill(w.status)}</td>
        <td><span className={`pill ${w.water_quality === 'Fail' ? 'bad' : w.water_quality === 'Monitor' ? 'warn' : 'ok'}`}>{w.water_quality}</span></td>
        <td>{healthPill(w.fill_pct, 50, 30)}</td>
        <td className="mono">{(w.next_sanitization || '').slice(0, 10)}</td>
        <td><span className={`pill ${w.risk_level === 'High' ? 'bad' : 'ok'}`}>{w.risk_level}</span></td>
      </tr>
    ),
  },
  moves: {
    label: 'Moves', fetch: api.moves,
    cols: ['ID', 'Asset', 'From', 'To', 'Priority', 'Date', 'Cost', 'Status'],
    row: m => (
      <tr key={m.move_id}>
        <td className="mono">{m.move_id}</td><td className="mono">{m.asset_id}</td>
        <td>{m.from_location}</td><td>{m.to_location}</td>
        <td><span className={`pill ${m.priority === 'Critical' ? 'bad' : m.priority === 'High' ? 'warn' : 'dim'}`}>{m.priority}</span></td>
        <td className="mono">{(m.move_date || '').slice(0, 10)}</td>
        <td className="mono">{money(m.estimated_move_cost)}</td>
        <td>{statusPill(m.status)}</td>
      </tr>
    ),
  },
}

function AssetPanel() {
  const [tab, setTab] = useState('vehicles')
  const [rows, setRows] = useState(null)
  const [err, setErr] = useState(null)

  useEffect(() => {
    setRows(null); setErr(null)
    TABS[tab].fetch().then(setRows).catch(e => setErr(e.message))
  }, [tab])

  const t = TABS[tab]
  return (
    <div className="panel">
      <div className="tabs" role="tablist">
        {Object.entries(TABS).map(([key, cfg]) => (
          <button key={key} role="tab" aria-selected={tab === key}
            className={`tab ${tab === key ? 'active' : ''}`} onClick={() => setTab(key)}>
            {cfg.label}
          </button>
        ))}
      </div>
      <div className="tablewrap">
        {err && <div className="error">Couldn’t load {t.label.toLowerCase()}: {err}</div>}
        {!rows && !err && <div className="loading">Loading {t.label.toLowerCase()}…</div>}
        {rows && (
          <table>
            <thead><tr>{t.cols.map(c => <th key={c}>{c}</th>)}</tr></thead>
            <tbody>{rows.map(t.row)}</tbody>
          </table>
        )}
      </div>
    </div>
  )
}

/* ── App ─────────────────────────────────────────────────── */
export default function App() {
  const [exec, setExec] = useState([])
  const [kpis, setKpis] = useState({ fleet: [], readiness: [] })
  const [financial, setFinancial] = useState([])
  const [regions, setRegions] = useState([])
  const [alerts, setAlerts] = useState([])
  const [actions, setActions] = useState([])
  const [recs, setRecs] = useState([])
  const [workflow, setWorkflow] = useState([])
  const [aiRecs, setAiRecs] = useState([])
  const [aiBusy, setAiBusy] = useState(false)
  const [aiErr, setAiErr] = useState(null)
  const [synced, setSynced] = useState(null)
  const [err, setErr] = useState(null)

  const load = useCallback(() => {
    Promise.all([
      api.executive(), api.kpis(), api.financial(), api.regions(),
      api.alerts(), api.actions(), api.recommendations(), api.workflow(),
    ]).then(([ex, k, f, rg, al, ac, rc, wf]) => {
      setExec(ex); setKpis(k); setFinancial(f); setRegions(rg)
      const order = { red: 0, yellow: 1, info: 2 }
      setAlerts(al.filter(x => x.status === 'new')
        .sort((a, b) => (order[a.severity] ?? 9) - (order[b.severity] ?? 9)))
      setActions(ac); setRecs(rc); setWorkflow(wf)
      setSynced(new Date()); setErr(null)
    }).catch(e => setErr(e.message))
  }, [])

  useEffect(() => { load(); api.aiRecs().then(setAiRecs).catch(() => {}) }, [load])

  const generateAI = async () => {
    setAiBusy(true); setAiErr(null) 
    try {
      const r = await fetch('/api/ai/recommendations/run', { method: 'POST' })
      if (!r.ok) { const d = await r.json().catch(() => ({})); throw new Error(d.detail || `HTTP ${r.status}`) }
      setAiRecs(await api.aiRecs())
    } catch (e) { setAiErr(e.message) } finally { setAiBusy(false) }
  }
  const rerun = async () => { await api.runRules(); load() }

  return (
    <div className="shell">
      <div className="topbar">
        <div className="wordmark">Phase 1<span>.</span></div>
        <div className="sub">Advanced Fleet Operations ·  pilot</div>
        <div className="sync">{synced ? `data as of ${synced.toLocaleTimeString()}` : 'connecting…'}</div>
        <button onClick={rerun}>Run rules</button>
      </div>

      {err && <div className="error">Backend unreachable ({err}). Is uvicorn running on :8000?</div>}

      <Section title="Executive View">
        <Cards items={exec} compact />
        <ExecChart items={exec} />
      </Section>
      <Section title="Fleet KPIs"><Cards items={kpis.fleet} /></Section>
      <Section title="Asset Readiness"><Cards items={kpis.readiness} /></Section>
      <Section title="Financial & Operations Summary"><Cards items={financial} /></Section>

      <div className="grid">
        <div className="stack">
          <ChatPanel />
          <AIRecommendations recs={aiRecs} onGenerate={generateAI} busy={aiBusy} error={aiErr} />
          <AlertsFeed alerts={alerts} />
          <Regions regions={regions} />
        </div>
        <div className="stack">
          <ActionRegister actions={actions} />
          <Recommendations recs={recs} />
          <AssetPanel />
         
        </div>
      </div>
    </div>
  )
}
