import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import { useAuth } from "./store"; import Landing from "./pages/Landing"; import Auth from "./pages/Auth";
import Analyze from "./pages/Analyze"; import Interview from "./pages/Interview";
function Shell({ children }: { children: React.ReactNode }) {
  const set = useAuth((s) => s.set);
  return (<div className="shell"><nav className="rail"><b>CareerIQ</b>
    <NavLink to="/analyze" className={({ isActive }) => (isActive ? "on" : "")}>Analyze</NavLink>
    <NavLink to="/interview" className={({ isActive }) => (isActive ? "on" : "")}>Interview</NavLink>
    <button className="btn ghost" onClick={() => set(null)}>Sign out</button></nav><main>{children}</main></div>);
}
export default function App() {
  const token = useAuth((s) => s.token);
  const guard = (el: JSX.Element) => (token ? <Shell>{el}</Shell> : <Navigate to="/login" />);
  return (<Routes><Route path="/" element={<Landing />} /><Route path="/login" element={<Auth />} />
    <Route path="/analyze" element={guard(<Analyze />)} /><Route path="/interview" element={guard(<Interview />)} /></Routes>);
}
