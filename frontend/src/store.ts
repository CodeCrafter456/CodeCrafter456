import { create } from "zustand";
type S = { token: string | null; set: (t: string | null) => void };
export const useAuth = create<S>((s) => ({ token: localStorage.getItem("ciq"), set: (t) => { t ? localStorage.setItem("ciq", t) : localStorage.removeItem("ciq"); s({ token: t }); } }));
