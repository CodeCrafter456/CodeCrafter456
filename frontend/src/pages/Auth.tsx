import { useState } from "react"; import { useNavigate } from "react-router-dom"; import { post } from "../api"; import { useAuth } from "../store";
export default function Auth() {
  const [mode, setMode] = useState<"login" | "register">("login"); const [f, setF] = useState({ email: "", password: "", consent_ai: false });
  const [err, setErr] = useState(""); const nav = useNavigate(); const set = useAuth((s) => s.set);
  const go = async (e: React.FormEvent) => { e.preventDefault(); setErr("");
    try { const r = await post(`/auth/${mode}`, mode === "login" ? { email: f.email, password: f.password } : f); set(r.token); nav("/analyze"); } catch (x: any) { setErr(x.message); } };
  return (<main style={{ margin: "0 auto" }}><h2>{mode === "login" ? "Sign in" : "Create account"}</h2><form onSubmit={go}>
    <label htmlFor="e">Email</label><input id="e" type="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} />
    <label htmlFor="p">Password (8+ characters)</label><input id="p" type="password" minLength={8} required value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} />
    {mode === "register" && <label style={{ fontWeight: 400 }}><input type="checkbox" style={{ width: "auto" }} checked={f.consent_ai} onChange={(e) => setF({ ...f, consent_ai: e.target.checked })} /> Allow my resume text to be sent to Gemini/Grok for deeper analysis. Without this, everything runs on the server only.</label>}
    {err && <p className="err" role="alert">{err}</p>}<p><button className="btn">{mode === "login" ? "Sign in" : "Create account"}</button>{" "}
    <button type="button" className="btn ghost" onClick={() => setMode(mode === "login" ? "register" : "login")}>{mode === "login" ? "Need an account?" : "Have an account?"}</button></p></form></main>);
}
