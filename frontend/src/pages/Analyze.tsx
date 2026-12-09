import { useEffect, useState } from "react"; import { api, post } from "../api";
const NAMES: Record<string, string> = { resume_understanding: "Reading resume", job_understanding: "Reading job description", industry_research: "Researching market", skill_gap: "Comparing skills", learning_roadmap: "Building roadmap" };
export default function Analyze() {
  const [f, setF] = useState({ title: "", jd_text: "", level: "junior", location: "", daily_hours: 2 }); const [file, setFile] = useState<File | null>(null);
  const [aid, setAid] = useState<number | null>(null); const [a, setA] = useState<any>(null); const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  const run = async (e: React.FormEvent) => { e.preventDefault(); setErr(""); setBusy(true); setA(null);
    try { const fd = new FormData(); fd.append("file", file!); const up = await api("/resumes/upload", { method: "POST", body: fd });
      const s = await post("/analysis/start", { ...f, resume_id: up.id }); setAid(s.id); } catch (x: any) { setErr(x.message); setBusy(false); } };
  useEffect(() => { if (!aid) return; const t = setInterval(async () => { const r = await api(`/analysis/${aid}`); setA(r);
      if (r.status !== "running") { clearInterval(t); setBusy(false); if (r.status === "failed") setErr(r.error); } }, 1000); return () => clearInterval(t); }, [aid]);
  const res = a?.result; const sc = res?.gap.score;
  return (<><h2>Analyze a resume against a job</h2>
    <form onSubmit={run}><label htmlFor="f">Resume (PDF, DOCX or TXT, max 5 MB)</label><input id="f" type="file" accept=".pdf,.docx,.txt" required onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      <label htmlFor="t">Target job title</label><input id="t" required value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} />
      <label htmlFor="j">Job description (paste the full text)</label><textarea id="j" required minLength={40} value={f.jd_text} onChange={(e) => setF({ ...f, jd_text: e.target.value })} />
      <label htmlFor="l">Level</label><select id="l" value={f.level} onChange={(e) => setF({ ...f, level: e.target.value })}><option value="intern">Intern</option><option value="junior">Junior</option><option value="mid">Mid</option><option value="senior">Senior</option></select>
      <label htmlFor="loc">Location (optional)</label><input id="loc" value={f.location} onChange={(e) => setF({ ...f, location: e.target.value })} />
      <p><button className="btn" disabled={busy}>{busy ? "Analyzing…" : "Run analysis"}</button></p></form>
    {err && <p className="err" role="alert">{err}</p>}
    {a && a.status === "running" && <ul className="steps">{Object.keys(NAMES).map((k) => <li key={k} className={a.progress.some((p: any) => p.agent === k) ? "done" : "muted"}>{NAMES[k]}</li>)}</ul>}
    {res && <><div className="gauge"><i style={{ left: sc.total + "%" }} /><b style={{ left: sc.total + "%" }}>{sc.total}</b></div>
      <p className="muted">{sc.note} Mode: {res.ai_mode}.{sc.excluded.length > 0 && ` Not scored (no basis in the job description): ${sc.excluded.join(", ")}.`}</p>
      <h3>Score parts</h3><p>{Object.entries(sc.components).map(([k, v]) => `${k} ${v ?? "n/a"}`).join("  |  ")}</p>
      <h3>Skills</h3>{Object.entries<any>(res.gap.skills).map(([k, v]) => <div key={k} className={"row " + v.class.split(" ")[0]}><div><b>{k}</b><small>{v.class}{v.required ? "" : " (preferred)"}</small></div>
        <small>{v.resume_evidence ? `Resume: “${v.resume_evidence}”` : "Not found in resume"}</small></div>)}
      {res.gap.gaps.length > 0 && <><h3>Other gaps</h3><ul>{res.gap.gaps.map((g: string) => <li key={g}>{g}</li>)}</ul></>}
      <h3>Market research ({res.research.status.replace("_", " ")})</h3>
      {res.research.sources.length === 0 ? <p className="muted">No live sources. Add a Gemini or Grok key in backend/.env and give consent to enable live research.</p> :
        <ul>{res.research.sources.map((s: any) => <li key={s.url}><a href={s.url} target="_blank" rel="noreferrer">{s.title || s.url}</a> <span className="tag">{s.provider}</span> <span className="muted">retrieved {s.retrieved}, {s.flag}</span></li>)}</ul>}
      <h3>Roadmap ({res.roadmap.daily_hours} h/day)</h3>{Object.entries<any>(res.roadmap.plan).map(([d, items]) => items.length > 0 && <div key={d}><b>By day {d}</b><ul>{items.map((i: any) => <li key={i.skill}>{i.task}{i.resources.map((r: any) => <> – <a href={r.url}>{r.name}</a></>)}</li>)}</ul></div>)}</>}</>);
}
