import { useAuth } from "./store";
export async function api<T = any>(path: string, opts: RequestInit = {}): Promise<T> {
  const token = useAuth.getState().token;
  const headers: Record<string, string> = { ...(opts.headers as any) };
  if (token) headers.Authorization = `Bearer ${token}`;
  if (opts.body && !(opts.body instanceof FormData)) headers["Content-Type"] = "application/json";
  const r = await fetch("/api" + path, { ...opts, headers });
  if (r.status === 401) useAuth.getState().set(null);
  if (!r.ok) { const e = await r.json().catch(() => ({})); throw new Error(typeof e.detail === "string" ? e.detail : "Something went wrong. Check your input and try again."); }
  return r.status === 204 ? (null as T) : r.json();
}
export const post = (p: string, b?: unknown) => api(p, { method: "POST", body: b ? JSON.stringify(b) : undefined });
