import { useState } from "react"; import { api, post } from "../api";
export default function Interview() {
  const [aid, setAid] = useState(""); const [diff, setDiff] = useState("Intermediate"); const [mode, setMode] = useState("Full Mixed");
  const [sid, setSid] = useState<number | null>(null); const [q, setQ] = useState<any>(null); const [ans, setAns] = useState(""); const [ev, setEv] = useState<any>(null);
  const [rep, setRep] = useState<any>(null); const [err, setErr] = useState("");
  const wrap = (fn: () => Promise<void>) => async () => { setErr(""); try { await fn(); } catch (x: any) { setErr(x.message); } };
  const start = wrap(async () => { const r = await post("/interview/start", { analysis_id: +aid, difficulty: diff, mode }); setSid(r.id); setQ({ ...r.question, index: 0, total: r.total }); setRep(null); });
  const send = wrap(async () => { setEv(await post(`/interview/${sid}/answer`, { answer: ans })); });
  const next = wrap(async () => { const r = await post(`/interview/${sid}/next-question`); setAns(""); setEv(null);
    if (r.done) { setRep(await api(`/interview/${sid}/report`)); setSid(null); setQ(null); } else setQ({ ...r.question, index: r.index, total: r.total }); });
  const end = wrap(async () => { await post(`/interview/${sid}/end`); setRep(await api(`/interview/${sid}/report`)); setSid(null); setQ(null); });
  return (<><h2>Mock interview</h2>{err && <p className="err" role="alert">{err}</p>}
    {!sid && !rep && <><label htmlFor="a">Analysis ID (shown in your analysis URL response, e.g. 1)</label><input id="a" value={aid} onChange={(e) => setAid(e.target.value)} />
      <label htmlFor="d">Difficulty</label><select id="d" value={diff} onChange={(e) => setDiff(e.target.value)}><option>Beginner</option><option>Intermediate</option><option>Advanced</option></select>
      <label htmlFor="m">Mode</label><select id="m" value={mode} onChange={(e) => setMode(e.target.value)}><option>Full Mixed</option><option>HR</option><option>Technical</option><option>Behavioral</option><option>Project</option></select>
      <p><button className="btn" disabled={!aid} onClick={start}>Start interview</button></p></>}
    {q && <><p className="muted">Question {q.index + 1} of {q.total} <span className="tag">{q.type}</span></p><div className="q">{q.text}</div>
      <textarea aria-label="Your answer" value={ans} disabled={!!ev} onChange={(e) => setAns(e.target.value)} />
      {!ev ? <p><button className="btn" disabled={!ans.trim()} onClick={send}>Submit answer</button> <button className="btn ghost" onClick={end}>End interview</button></p> :
        <><h3>Score {ev.total}/100</h3><p className="muted">{Object.entries(ev.scores).map(([k, v]) => `${k} ${v}`).join(" | ")}</p>
          <ul>{ev.tips.map((t: string) => <li key={t}>{t}</li>)}</ul><p><b>Follow-up:</b> {ev.follow_up}</p>
          <p className="muted">Scored by {ev.method} rules. It checks structure and coverage, not factual correctness.</p><button className="btn" onClick={next}>Next question</button></>}</>}
    {rep && <><h3>Report: {rep.total}/100</h3><p>{Object.entries(rep.by_type).map(([k, v]) => `${k} ${v}`).join(" | ")}</p>
      {rep.weakest && <p><b>Weakest:</b> {rep.weakest.question} ({rep.weakest.total})</p>}{rep.strongest && <p><b>Strongest:</b> {rep.strongest.question} ({rep.strongest.total})</p>}
      <p className="muted">{rep.method}</p></>}</>);
}
