"use client";

import { useEffect, useState } from "react";

const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8080").replace(/\/$/, "");
const API = `${API_BASE}/api`;

type Job = {
  id: number;
  portal: string;
  job_title: string | null;
  company: string | null;
  location: string | null;
  job_url: string | null;
  status: string;
  created_at: string;
  posted_at: string | null;
  archetype: string | null;
  match_score: number | null;
  match_terms: string | null;
  cv_pdf_path: string | null;
  origin: string | null;
};

const fmtAge = (iso: string | null) => {
  if (!iso) return "—";
  const then = new Date(iso).getTime();
  if (isNaN(then)) return "—";
  const h = Math.floor((Date.now() - then) / 3.6e6);
  if (h < 1) return "just now";
  if (h < 24) return `${h}h ago`;
  return `${Math.floor(h / 24)}d ago`;
};

type SchedulerStatus = {
  running: boolean;
  interval_seconds: number;
  last_summary: { discovered?: number; duplicates?: number; total?: number } | null;
};

const STATUSES = [
  "discovered", "queued", "prepared", "submitted",
  "interview", "assessment", "offer", "rejected",
];

const STATUS_COLOR: Record<string, string> = {
  discovered: "#64748b", queued: "#6366f1", prepared: "#0891b2",
  submitted: "#7c3aed", interview: "#16a34a", assessment: "#d97706",
  offer: "#15803d", rejected: "#dc2626",
};

const fmtInterval = (s: number) =>
  !s ? "off" : s < 60 ? `${s}s` : s < 3600 ? `${Math.round(s / 60)} min` : `${Math.round(s / 360) / 10} hr`;

export default function Dashboard() {
  const [jobs, setJobs] = useState<Job[]>([]);
  const [status, setStatus] = useState<SchedulerStatus | null>(null);
  const [filter, setFilter] = useState<string>("all");
  const [portal, setPortal] = useState<string>("all");
  const [origin, setOrigin] = useState<string>("all");  // all | recommended | searched
  const [error, setError] = useState<string>("");
  const [busy, setBusy] = useState<string>("");

  // CV generator panel
  const [archetypes, setArchetypes] = useState<string[]>([]);
  const [archetype, setArchetype] = useState<string>("genai-agentic");
  const [jd, setJd] = useState<string>("");
  const [cvMsg, setCvMsg] = useState<string>("");

  // Live search across integrations
  const [q, setQ] = useState<string>("");
  const [searchMsg, setSearchMsg] = useState<string>("");
  const [searchResults, setSearchResults] = useState<Job[]>([]);
  const [searchedFor, setSearchedFor] = useState<string>("");

  // Match detail modal
  const [matchDetail, setMatchDetail] = useState<any | null>(null);
  const [matchLoading, setMatchLoading] = useState<boolean>(false);

  // Per-row CV generation
  const [cvBusyId, setCvBusyId] = useState<number | null>(null);

  // Connection checkpoints
  const [connections, setConnections] = useState<any[]>([]);
  const [connMsg, setConnMsg] = useState<string>("");

  // Target locations (user preference)
  const [locations, setLocations] = useState<string[]>([]);
  const [allLocs, setAllLocs] = useState<string[]>([]);
  const [locInput, setLocInput] = useState<string>("");

  const load = async () => {
    try {
      setError("");
      const [s, l, c, loc] = await Promise.all([
        fetch(`${API}/scheduler/status`).then((r) => r.json()),
        fetch(`${API}/logs/?limit=300`).then((r) => r.json()),
        fetch(`${API}/connections/`).then((r) => r.json()).catch(() => []),
        fetch(`${API}/settings/locations`).then((r) => r.json()).catch(() => null),
      ]);
      setStatus(s);
      setJobs(l);
      setConnections(Array.isArray(c) ? c : []);
      if (loc?.locations) {
        setLocations(loc.locations);
        if (Array.isArray(loc.default)) setAllLocs(loc.default);
      }
    } catch {
      setError("Cannot reach backend on " + API_BASE + ". Is uvicorn running?");
    }
  };

  useEffect(() => {
    load();
    fetch(`${API}/cv/archetypes`)
      .then((r) => r.json())
      .then((d) => {
        setArchetypes(d.archetypes || []);
        if (d.archetypes?.length) setArchetype(d.archetypes[0]);
      })
      .catch(() => {});
  }, []);

  const upgradeCv = async (id: number) => {
    setCvBusyId(id);
    try {
      const res = await fetch(`${API}/cv/for-job/${id}`, { method: "POST" });
      if (!res.ok) {
        const e = await res.json().catch(() => ({}));
        alert("CV generation failed: " + (e.detail || res.statusText));
        return;
      }
      // flip the row to "CV ready" in both tables, then open the PDF
      const patch = (arr: Job[]) => arr.map((j) => (j.id === id ? { ...j, cv_pdf_path: "ready" } : j));
      setJobs(patch);
      setSearchResults(patch);
      window.open(`${API}/cv/file/${id}`, "_blank");
    } finally {
      setCvBusyId(null);
    }
  };

  const persistLocations = async (list: string[]) => {
    setLocations(list);
    try {
      await fetch(`${API}/settings/locations`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ locations: list }),
      });
      setConnMsg(`Target locations updated (${list.length}) — new discovery + searches use them.`);
      await load();
    } catch {
      setConnMsg("Could not save locations.");
    }
  };

  const toggleLocation = (tok: string) => {
    const t = tok.toLowerCase();
    persistLocations(locations.includes(t) ? locations.filter((x) => x !== t) : [...locations, t]);
  };

  const addCustomLocation = () => {
    const extra = locInput.split(",").map((s) => s.trim().toLowerCase()).filter(Boolean);
    if (!extra.length) return;
    setLocInput("");
    persistLocations(Array.from(new Set([...locations, ...extra])));
  };

  const requestLogin = async (platform: string) => {
    try {
      await fetch(`${API}/connections/${platform}/request-login`, { method: "POST" });
      setConnMsg(`${platform}: sign in inside the automation Chrome window, then tell Claude "in" to verify. The session persists there.`);
      await load();
    } catch {
      setConnMsg("Could not request login.");
    }
  };

  const openMatch = async (id: number) => {
    setMatchLoading(true);
    setMatchDetail({ loading: true });
    try {
      const d = await fetch(`${API}/logs/${id}/match`).then((r) => r.json());
      setMatchDetail(d);
    } catch {
      setMatchDetail({ error: "Could not load match detail." });
    } finally {
      setMatchLoading(false);
    }
  };

  const runSearch = async () => {
    const query = q.trim();
    if (!query) return;
    setBusy("search");
    setSearchMsg("Searching Adzuna, Himalayas, ATS boards, Braintrust…");
    try {
      const res = await fetch(`${API}/jobfinder/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query }),
      });
      const d = await res.json();
      if (!res.ok) { setSearchMsg("Error: " + (d.detail || res.statusText)); return; }
      setSearchResults((d.results || []) as Job[]);
      setSearchedFor(query);
      setSearchMsg(`"${query}": ${(d.results || []).length} matches · ${d.discovered} new. Click “Upgrade CV” on a row to tailor one.`);
      await load();
    } catch {
      setSearchMsg("Search failed — is the backend running?");
    } finally {
      setBusy("");
    }
  };

  const runDiscovery = async () => {
    setBusy("run");
    try {
      await fetch(`${API}/scheduler/run-once`, { method: "POST" });
      await load();
    } finally {
      setBusy("");
    }
  };

  const changeStatus = async (id: number, newStatus: string) => {
    setJobs((prev) => prev.map((j) => (j.id === id ? { ...j, status: newStatus } : j)));
    await fetch(`${API}/logs/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status: newStatus }),
    });
  };

  const generateCv = async () => {
    setBusy("cv");
    setCvMsg("");
    try {
      const res = await fetch(`${API}/cv/generate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ archetype, jd_text: jd || null }),
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        setCvMsg("Error: " + (err.detail || res.statusText));
        return;
      }
      const excluded = res.headers.get("X-Excluded-Unsure") || "0";
      const blob = await res.blob();
      window.open(URL.createObjectURL(blob), "_blank");
      setCvMsg(`Generated. ${excluded} unverified bullet(s) excluded.`);
    } catch {
      setCvMsg("Failed to generate CV.");
    } finally {
      setBusy("");
    }
  };

  const shown = jobs
    .filter((j) =>
      (filter === "all" || j.status === filter) &&
      (portal === "all" || j.portal === portal) &&
      (origin === "all" || (j.origin || "recommended") === origin))
    .slice()
    .sort((a, b) => {
      const pa = a.posted_at ? new Date(a.posted_at).getTime() : 0;
      const pb = b.posted_at ? new Date(b.posted_at).getTime() : 0;
      return pb - pa || b.id - a.id;  // freshest first, then newest row
    });
  const counts = jobs.reduce<Record<string, number>>((a, j) => {
    a[j.status] = (a[j.status] || 0) + 1;
    return a;
  }, {});
  const portalCounts = jobs.reduce<Record<string, number>>((a, j) => {
    a[j.portal] = (a[j.portal] || 0) + 1;
    return a;
  }, {});
  const portals = Object.keys(portalCounts).sort();
  const originCounts = jobs.reduce<Record<string, number>>((a, j) => {
    const o = j.origin || "recommended";
    a[o] = (a[o] || 0) + 1;
    return a;
  }, {});

  const renderRow = (j: Job) => (
    <tr key={j.id} style={S.tr}>
      <td style={S.td}>{j.job_title || "—"}</td>
      <td style={S.td}>{j.company || "—"}</td>
      <td style={{ ...S.td, color: "#64748b", whiteSpace: "nowrap" }}>{fmtAge(j.posted_at)}</td>
      <td style={{ ...S.td, maxWidth: 230 }}>
        {j.match_score != null && j.match_score > 0 ? (
          <div onClick={() => openMatch(j.id)} title="Click for JD gap analysis"
               style={{ cursor: "pointer" }}>
            <span style={{ fontSize: 12, color: "#4f46e5", textDecoration: "underline dotted" }}>
              <b>{j.match_score}</b>{j.archetype ? ` · ${j.archetype.replace("-", "/")}` : ""}
            </span>
            {j.match_terms && (
              <div style={{ fontSize: 10.5, color: "#16a34a", maxWidth: 220, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
                ✓ {j.match_terms}
              </div>
            )}
          </div>
        ) : <span style={{ color: "#cbd5e1" }}>—</span>}
      </td>
      <td style={{ ...S.td, color: "#64748b" }}>{j.portal}</td>
      <td style={S.td}>
        <select
          value={j.status}
          onChange={(e) => changeStatus(j.id, e.target.value)}
          style={{ ...S.statusSelect, color: STATUS_COLOR[j.status] || "#334155", borderColor: (STATUS_COLOR[j.status] || "#cbd5e1") + "55" }}
        >
          {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
        </select>
      </td>
      <td style={{ ...S.td, whiteSpace: "nowrap" }}>
        {j.cv_pdf_path ? (
          <>
            <a style={{ ...S.link, color: "#16a34a" }} href={`${API}/cv/file/${j.id}`} target="_blank" rel="noreferrer">CV ready ↓</a>
            <button onClick={() => upgradeCv(j.id)} disabled={cvBusyId === j.id} title="Regenerate CV"
                    style={{ ...S.cvBtn, marginLeft: 6, padding: "2px 6px" }}>{cvBusyId === j.id ? "…" : "↻"}</button>
          </>
        ) : (
          <button onClick={() => upgradeCv(j.id)} disabled={cvBusyId === j.id} style={S.cvBtn}>
            {cvBusyId === j.id ? "Generating…" : "Upgrade CV"}
          </button>
        )}
      </td>
      <td style={S.td}>
        {j.job_url
          ? <a style={S.link} href={j.job_url} target="_blank" rel="noreferrer">open ↗</a>
          : <a style={{ ...S.link, color: "#64748b" }}
               href={`https://www.google.com/search?q=${encodeURIComponent([j.job_title, j.company, j.portal, "job"].filter(Boolean).join(" "))}`}
               target="_blank" rel="noreferrer" title="No direct link — search for this posting">find ↗</a>}
      </td>
    </tr>
  );

  const renderTable = (rows: Job[], empty: string) => (
    <div style={{ overflowX: "auto" }}>
      <table style={S.table}>
        <thead>
          <tr>
            <th style={S.th}>Role</th><th style={S.th}>Company</th><th style={S.th}>Posted</th>
            <th style={S.th}>Match</th><th style={S.th}>Source</th><th style={S.th}>Status</th>
            <th style={S.th}>CV</th><th style={S.th}></th>
          </tr>
        </thead>
        <tbody>
          {rows.map(renderRow)}
          {rows.length === 0 && (
            <tr><td style={{ ...S.td, color: "#94a3b8" }} colSpan={8}>{empty}</td></tr>
          )}
        </tbody>
      </table>
    </div>
  );

  return (
    <main style={S.page}>
      <div style={S.wrap}>
        <header style={S.header}>
          <div>
            <p style={S.kicker}>Fetch + track only · never applies, never sends</p>
            <h1 style={S.title}>Job Search Cockpit</h1>
          </div>
          <button style={S.btnGhost} onClick={load}>Refresh</button>
        </header>

        {error && <div style={S.alert}>{error}</div>}

        {/* Scheduler strip */}
        <section style={S.strip}>
          <div style={S.stripItem}>
            <span style={S.label}>Scheduler</span>
            <b>{status?.running ? "Running" : "Idle"}</b>
          </div>
          <div style={S.stripItem}>
            <span style={S.label}>Cadence</span>
            <b>{status ? fmtInterval(status.interval_seconds) : "—"}</b>
          </div>
          <div style={S.stripItem}>
            <span style={S.label}>Last cycle</span>
            <b>{status?.last_summary
              ? `+${status.last_summary.discovered ?? 0} new / ${status.last_summary.total ?? 0}`
              : "—"}</b>
          </div>
          <button style={S.btnPrimary} onClick={runDiscovery} disabled={busy === "run"}>
            {busy === "run" ? "Running…" : "Run discovery"}
          </button>
        </section>

        {/* Connection checkpoints */}
        {connections.length > 0 && (
          <section style={S.card}>
            <h2 style={S.h2}>Connections</h2>
            <p style={S.helper}>What's live. Browser logins are set when a browser fetch runs; API sources are checked live. ✅ connected · ❌ not connected.</p>
            {connMsg && <div style={{ background: "#eef2ff", border: "1px solid #c7d2fe", color: "#3730a3", borderRadius: 9, padding: "8px 12px", fontSize: 13, marginBottom: 10 }}>{connMsg}</div>}
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              {connections.map((c, i) => (
                <div key={i} style={{ display: "flex", alignItems: "center", gap: 9, border: `1px solid ${c.connected ? "#bbf7d0" : "#fecaca"}`, background: c.connected ? "#f0fdf4" : "#fef2f2", borderRadius: 10, padding: "8px 12px", minWidth: 220 }}>
                  <span style={{ fontSize: 15 }}>{c.connected ? "✅" : "❌"}</span>
                  <div style={{ flex: 1 }}>
                    <div style={{ fontWeight: 700, fontSize: 13, color: "#0f172a" }}>{c.platform}</div>
                    <div style={{ fontSize: 10.5, color: "#64748b" }}>{c.category} · {c.detail}</div>
                  </div>
                  {String(c.category).startsWith("browser") && !c.connected && (
                    c.blocked
                      ? <span style={{ fontSize: 11, fontWeight: 700, color: "#94a3b8" }}>⛔ blocked</span>
                      : <button style={{ ...S.cvBtn, background: "#fee2e2", color: "#b91c1c", borderColor: "#fecaca" }}
                                onClick={() => requestLogin(c.platform)}>Log in ↗</button>
                  )}
                </div>
              ))}
            </div>
          </section>
        )}

        {/* Target locations */}
        <section style={S.card}>
          <h2 style={S.h2}>Target locations</h2>
          <p style={S.helper}>Click to select which locations to fetch (filled = on). Default is none selected → no location filter (all locations). Select chips to scope; add custom ones below.</p>
          <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 12 }}>
            {Array.from(new Set([...allLocs, ...locations])).map((l) => {
              const on = locations.includes(l);
              return (
                <button key={l} onClick={() => toggleLocation(l)} title={on ? "Click to remove" : "Click to add"}
                  style={{
                    fontSize: 12, fontWeight: 600, cursor: "pointer", borderRadius: 999, padding: "3px 11px",
                    border: `1px solid ${on ? "#0d9488" : "#e2e8f0"}`,
                    background: on ? "#0d9488" : "#fff",
                    color: on ? "#fff" : "#94a3b8",
                  }}>
                  {on ? "✓ " : "+ "}{l}
                </button>
              );
            })}
          </div>
          <div style={S.cvRow}>
            <input style={{ ...S.select, flex: 1, minWidth: 300 }} value={locInput}
                   onChange={(e) => setLocInput(e.target.value)}
                   onKeyDown={(e) => { if (e.key === "Enter") addCustomLocation(); }}
                   placeholder="add a custom location, e.g. remote (india), kochi…" />
            <button style={S.btnPrimary} onClick={addCustomLocation}>Add</button>
          </div>
        </section>

        {/* Live search across integrations */}
        <section style={S.card}>
          <h2 style={S.h2}>Find jobs</h2>
          <p style={S.helper}>Search your integrations (Adzuna, Himalayas, ATS boards, Braintrust) for a role. Fresh matches land in the pipeline below, top ones with a tailored CV.</p>
          <div style={S.cvRow}>
            <input
              style={{ ...S.select, flex: 1, minWidth: 260 }}
              placeholder="e.g. senior AI engineer, backend python, founding engineer…"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter") runSearch(); }}
            />
            <button style={S.btnPrimary} onClick={runSearch} disabled={busy === "search"}>
              {busy === "search" ? "Searching…" : "Find jobs"}
            </button>
            {searchMsg && <span style={S.cvMsg}>{searchMsg}</span>}
          </div>
        </section>

        {/* Search results */}
        {searchedFor && (
          <section style={S.card}>
            <div style={S.tableHead}>
              <h2 style={S.h2}>Results for “{searchedFor}” ({searchResults.length})</h2>
              <button style={S.btnGhost} onClick={() => { setSearchedFor(""); setSearchResults([]); }}>Clear</button>
            </div>
            {renderTable(searchResults, "No matches found across your integrations for this query.")}
          </section>
        )}

        {/* CV generator */}
        <section style={S.card}>
          <h2 style={S.h2}>Generate a tailored CV</h2>
          <p style={S.helper}>Clean, placeholder-free PDF from your master CV. Paste a JD to mirror its keywords. Unverified bullets are excluded automatically.</p>
          <div style={S.cvRow}>
            <select style={S.select} value={archetype} onChange={(e) => setArchetype(e.target.value)}>
              {(archetypes.length ? archetypes : [archetype]).map((a) => (
                <option key={a} value={a}>{a}</option>
              ))}
            </select>
            <button style={S.btnPrimary} onClick={generateCv} disabled={busy === "cv"}>
              {busy === "cv" ? "Generating…" : "Generate CV → PDF"}
            </button>
            {cvMsg && <span style={S.cvMsg}>{cvMsg}</span>}
          </div>
          <textarea
            style={S.textarea}
            placeholder="Optional: paste the job description here to tailor keyword ordering…"
            value={jd}
            onChange={(e) => setJd(e.target.value)}
          />
        </section>

        {/* Jobs table */}
        <section style={S.card}>
          <div style={S.tableHead}>
            <h2 style={S.h2}>Pipeline ({shown.length}{shown.length !== jobs.length ? ` of ${jobs.length}` : ""})</h2>
            <div style={{ display: "flex", flexDirection: "column", gap: 8, alignItems: "flex-end" }}>
              <div style={S.filters}>
                <span style={S.filterLabel}>view</span>
                <Chip active={origin === "all"} onClick={() => setOrigin("all")} label={`all ${jobs.length}`} color="#334155" />
                <Chip active={origin === "recommended"} onClick={() => setOrigin("recommended")} label={`recommended ${originCounts["recommended"] || 0}`} color="#7c3aed" />
                <Chip active={origin === "searched"} onClick={() => setOrigin("searched")} label={`searched ${originCounts["searched"] || 0}`} color="#0d9488" />
              </div>
              <div style={S.filters}>
                <span style={S.filterLabel}>source</span>
                <Chip active={portal === "all"} onClick={() => setPortal("all")} label={`all ${jobs.length}`} color="#334155" />
                {portals.map((p) => (
                  <Chip key={p} active={portal === p} onClick={() => setPortal(p)} label={`${p} ${portalCounts[p]}`} color="#0f766e" />
                ))}
              </div>
              <div style={S.filters}>
                <span style={S.filterLabel}>status</span>
                <Chip active={filter === "all"} onClick={() => setFilter("all")} label="all" color="#334155" />
                {STATUSES.filter((s) => counts[s]).map((s) => (
                  <Chip key={s} active={filter === s} onClick={() => setFilter(s)} label={`${s} ${counts[s]}`} color={STATUS_COLOR[s]} />
                ))}
              </div>
            </div>
          </div>
          {renderTable(shown, "No jobs yet. Use Find jobs or Run discovery.")}
        </section>
      </div>

      {matchDetail && (
        <div style={S.overlay} onClick={() => setMatchDetail(null)}>
          <div style={S.modal} onClick={(e) => e.stopPropagation()}>
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start" }}>
              <h2 style={S.h2}>Match detail</h2>
              <button style={S.btnGhost} onClick={() => setMatchDetail(null)}>Close</button>
            </div>
            {matchDetail.loading && <p style={S.helper}>Analyzing the JD…</p>}
            {matchDetail.error && <p style={{ color: "#dc2626" }}>{matchDetail.error}</p>}
            {matchDetail.has_jd === false && <p style={S.helper}>{matchDetail.note}</p>}
            {matchDetail.has_jd && (
              <div>
                <p style={{ margin: "2px 0 12px", color: "#0f172a" }}>
                  <b>{matchDetail.job_title}</b> · {matchDetail.company} — score <b>{matchDetail.score}</b> · {String(matchDetail.archetype).replace("-", "/")}
                </p>
                <Chips label="✓ Matched (your real CV skills found in this JD)" items={matchDetail.matched} color="#16a34a" empty="none" />
                <Chips label="Skills mentioned in the JD" items={matchDetail.required} color="#475569" empty="no named skills detected" />
                <div style={{ fontSize: 10.5, color: "#94a3b8", marginTop: -6, marginBottom: 12 }}>
                  Keyword presence, not requirement-strength — may include nice-to-haves or company boilerplate, so read against the real posting.
                </div>
                <Chips label="✗ Mentioned in JD but not in your CV" items={matchDetail.missing} color="#d97706" empty="none — you cover everything the JD names" />
                <p style={{ ...S.helper, marginTop: 14, borderTop: "1px solid #eef2f7", paddingTop: 10 }}>
                  <b>How your CV handled this:</b> {matchDetail.how_handled}
                </p>
              </div>
            )}
          </div>
        </div>
      )}
    </main>
  );
}

function Chip({ label, active, onClick, color }: { label: string; active: boolean; onClick: () => void; color: string }) {
  return (
    <button
      onClick={onClick}
      style={{
        border: `1px solid ${active ? color : "#e2e8f0"}`,
        background: active ? color : "#fff",
        color: active ? "#fff" : "#475569",
        borderRadius: 999, padding: "3px 11px", fontSize: 12, cursor: "pointer", fontWeight: 600,
      }}
    >
      {label}
    </button>
  );
}

function Chips({ label, items, color, empty }: { label: string; items?: string[]; color: string; empty: string }) {
  const list = items || [];
  return (
    <div style={{ marginBottom: 12 }}>
      <div style={{ fontSize: 11, textTransform: "uppercase", letterSpacing: 0.5, color: "#94a3b8", marginBottom: 5 }}>{label}</div>
      {list.length ? (
        <div style={{ display: "flex", flexWrap: "wrap", gap: 6 }}>
          {list.map((t, i) => (
            <span key={i} style={{ fontSize: 12, fontWeight: 600, color, background: color + "14", border: `1px solid ${color}33`, borderRadius: 999, padding: "3px 10px" }}>{t}</span>
          ))}
        </div>
      ) : <span style={{ fontSize: 12, color: "#94a3b8" }}>{empty}</span>}
    </div>
  );
}

const S: Record<string, React.CSSProperties> = {
  overlay: { position: "fixed", inset: 0, background: "rgba(15,23,42,.45)", display: "flex", alignItems: "center", justifyContent: "center", padding: 20, zIndex: 50 },
  modal: { background: "#fff", borderRadius: 16, padding: 24, maxWidth: 640, width: "100%", maxHeight: "85vh", overflowY: "auto", boxShadow: "0 20px 60px rgba(0,0,0,.25)" },
  page: { minHeight: "100vh", background: "linear-gradient(135deg,#eef2ff,#ecfeff)", padding: "28px 20px", fontFamily: "-apple-system,BlinkMacSystemFont,Segoe UI,sans-serif" },
  wrap: { maxWidth: 1080, margin: "0 auto", display: "flex", flexDirection: "column", gap: 18 },
  header: { display: "flex", justifyContent: "space-between", alignItems: "flex-end" },
  kicker: { textTransform: "uppercase", letterSpacing: 1, fontSize: 11, color: "#6366f1", fontWeight: 700, margin: 0 },
  title: { fontSize: 34, fontWeight: 800, color: "#0f172a", margin: "4px 0 0" },
  alert: { background: "#fef2f2", color: "#b91c1c", border: "1px solid #fecaca", borderRadius: 10, padding: "10px 14px", fontSize: 14 },
  strip: { display: "flex", gap: 24, alignItems: "center", background: "#fff", borderRadius: 14, padding: "14px 20px", boxShadow: "0 1px 3px rgba(0,0,0,.06)" },
  stripItem: { display: "flex", flexDirection: "column", gap: 2 },
  label: { fontSize: 11, color: "#94a3b8", textTransform: "uppercase", letterSpacing: 0.5 },
  card: { background: "#fff", borderRadius: 16, padding: 22, boxShadow: "0 1px 3px rgba(0,0,0,.06)" },
  h2: { fontSize: 18, fontWeight: 700, color: "#0f172a", margin: "0 0 4px" },
  helper: { fontSize: 13, color: "#64748b", margin: "0 0 14px" },
  cvRow: { display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap", marginBottom: 10 },
  select: { padding: "9px 12px", borderRadius: 9, border: "1px solid #cbd5e1", fontSize: 14, background: "#fff" },
  textarea: { width: "100%", minHeight: 70, padding: 12, borderRadius: 9, border: "1px solid #cbd5e1", fontSize: 13, fontFamily: "inherit", resize: "vertical", boxSizing: "border-box" },
  cvMsg: { fontSize: 13, color: "#475569" },
  tableHead: { display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 10, marginBottom: 12 },
  filters: { display: "flex", gap: 6, flexWrap: "wrap", alignItems: "center" },
  filterLabel: { fontSize: 10, textTransform: "uppercase", letterSpacing: 0.5, color: "#94a3b8", marginRight: 2 },
  table: { width: "100%", borderCollapse: "collapse", fontSize: 14 },
  th: { textAlign: "left", padding: "8px 10px", fontSize: 11, textTransform: "uppercase", letterSpacing: 0.5, color: "#94a3b8", borderBottom: "1px solid #e2e8f0" },
  tr: { borderBottom: "1px solid #f1f5f9" },
  td: { padding: "9px 10px", color: "#1e293b", verticalAlign: "middle" },
  statusSelect: { padding: "4px 8px", borderRadius: 7, border: "1px solid", fontSize: 12, fontWeight: 700, background: "#fff", cursor: "pointer" },
  link: { color: "#6366f1", textDecoration: "none", fontSize: 13, fontWeight: 600 },
  btnPrimary: { background: "#6366f1", color: "#fff", border: "none", borderRadius: 9, padding: "9px 16px", fontWeight: 700, fontSize: 14, cursor: "pointer" },
  btnGhost: { background: "#fff", color: "#475569", border: "1px solid #cbd5e1", borderRadius: 9, padding: "8px 14px", fontWeight: 600, fontSize: 14, cursor: "pointer" },
  cvBtn: { background: "#eef2ff", color: "#4f46e5", border: "1px solid #c7d2fe", borderRadius: 7, padding: "4px 10px", fontWeight: 700, fontSize: 11.5, cursor: "pointer" },
};
