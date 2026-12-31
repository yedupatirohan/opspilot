import { useEffect, useState } from "react";

const LEVELS = ["critical", "high", "medium", "low"];

async function api(path, options) {
  const res = await fetch("/api" + path, options);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : `Request failed (${res.status})`);
  return data;
}

export default function App() {
  const [incidents, setIncidents] = useState([]);
  const [docs, setDocs] = useState([]);
  const [filter, setFilter] = useState("");
  const [selected, setSelected] = useState(null);
  const [result, setResult] = useState(null);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState("");
  const [error, setError] = useState("");

  const load = async () => {
    setIncidents(await api("/incidents?limit=100"));
    setDocs(await api("/documents"));
  };
  const run = async (label, work) => {
    setBusy(label); setError("");
    try { await work(); await load(); } catch (e) { setError(e.message); }
    setBusy("");
  };
  useEffect(() => { run("Loading", async () => {}); }, []);

  const open = (id) => run("Loading", async () => {
    setSelected(id);
    setResult(await api(`/incidents/${id}/report`).catch(() => null));
  });
  const create = (e) => {
    e.preventDefault();
    const form = e.target;
    run("Creating", async () => {
      const made = await api("/incidents", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify(Object.fromEntries(new FormData(form))) });
      form.reset(); setSelected(made.id); setResult(null);
    });
  };
  const investigate = () => run("Investigating (this can take a few minutes)", async () => {
    await api(`/incidents/${selected}/investigate`, { method: "POST" });
    setResult(await api(`/incidents/${selected}/report`));
  });
  const decide = (decision) => run("Saving", async () => {
    const login = await api("/auth/login", { method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }) });
    await api(`/approvals/${result.approval_id}/${decision}`, { method: "POST",
      headers: { Authorization: `Bearer ${login.access_token}` } });
    setPassword("");
    setResult(await api(`/incidents/${selected}/report`));
  });
  const upload = (e) => {
    const input = e.target;
    const body = new FormData();
    body.append("file", input.files[0]);
    run("Indexing", async () => { await api("/documents/upload", { method: "POST", body }); input.value = ""; });
  };

  const incident = incidents.find((i) => i.id === selected);
  const report = result?.report;
  const cite = (ids) => ids.map((n) => report.sources.find((s) => s.id === n)?.filename).join(", ");

  return (
    <main>
      <header><h1>OpsPilot</h1><span>{busy}</span></header>
      {error && <p className="error">{error}</p>}
      <section className="stats">
        <div><b>{incidents.length}</b>Total</div>
        {LEVELS.map((l) => <div key={l}><b className={l}>{incidents.filter((i) => i.severity === l).length}</b>{l}</div>)}
      </section>
      <div className="grid">
        <aside>
          <form className="card" onSubmit={create}>
            <h2>New incident</h2>
            <input name="title" placeholder="Title" minLength="3" required />
            <textarea name="description" placeholder="What is happening?" minLength="10" required />
            <button disabled={!!busy}>Create</button>
          </form>
          <div className="card">
            <h2>Incidents</h2>
            <select value={filter} onChange={(e) => setFilter(e.target.value)}>
              <option value="">All severities</option>
              {LEVELS.map((l) => <option key={l}>{l}</option>)}
            </select>
            {incidents.filter((i) => !filter || i.severity === filter).map((i) => (
              <button key={i.id} className={"row" + (i.id === selected ? " active" : "")} disabled={!!busy} onClick={() => open(i.id)}>
                #{i.id} {i.title}<small className={i.severity}>{i.severity || "new"} · {i.status}</small>
              </button>
            ))}
          </div>
          <div className="card">
            <h2>Knowledge base</h2>
            <input type="file" accept=".pdf,.txt,.md" onChange={upload} disabled={!!busy} />
            {docs.map((d) => <p key={d.id}>{d.filename} <small>{d.status}</small></p>)}
          </div>
        </aside>
        <article className="card">
          {!incident ? <p>Select or create an incident.</p> : <>
            <h2>{incident.title}</h2>
            <p>{incident.description}</p>
            <button onClick={investigate} disabled={!!busy}>Investigate</button>
            {report && <>
              <p>Status: <b>{result.status}</b>{report.retrieval_confidence && ` · retrieval score ${report.retrieval_confidence}`}</p>
              <p className="flow">{result.agents.map((a, n) => <span key={n}>{a}</span>)}</p>
              {report.causes && <>
                <h3>Root causes</h3>
                <ol>{report.causes.map((c, n) => <li key={n}>{c.cause}<small>{cite(c.sources)}</small></li>)}</ol>
                <h3>Resolution steps</h3>
                <ol>{report.steps.map((s, n) => <li key={n}>{s.risky && <em>RISKY </em>}{s.action}<small>{cite(s.sources)}</small></li>)}</ol>
              </>}
              {(report.model_warnings || report.unsupported)?.length > 0 && <>
                <h3>Check these by hand</h3>
                <ul>{(report.model_warnings || report.unsupported).map((w, n) => <li key={n}>{w}</li>)}</ul>
              </>}
              {result.approval_id && <div className="approval">
                <h3>Human approval needed</h3>
                <input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} />
                <input type="password" placeholder="Password" value={password} onChange={(e) => setPassword(e.target.value)} />
                <button onClick={() => decide("approve")} disabled={!!busy}>Approve</button>
                <button onClick={() => decide("reject")} disabled={!!busy}>Reject</button>
              </div>}
            </>}
          </>}
        </article>
      </div>
    </main>
  );
}
