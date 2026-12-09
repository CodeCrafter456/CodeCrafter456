import re
WEAK = re.compile(r"^\s*[-•*]?\s*(responsible for|worked on|helped|assisted|involved in|duties included)", re.I)
def suggestions(text: str, exp_text: str, missing_sections: list[str], jd_missing: list[str]) -> list[dict]:
    out = []
    for s in missing_sections:
        out.append({"type": "section", "text": f"Add a {s} section", "needs_user_verification": False})
    for line in (exp_text or text).splitlines():
        l = line.strip()
        if len(l) < 25: continue
        if WEAK.match(l): out.append({"type": "verb", "original": l, "text": "Start with a stronger action verb (built, led, reduced, shipped)", "needs_user_verification": False})
        if l.startswith(("-", "•", "*")) and not re.search(r"\d", l):
            out.append({"type": "metric", "original": l, "text": "Add a real number (users, time saved, size). Only include it if true.", "needs_user_verification": True})
    for k in jd_missing:
        out.append({"type": "ats", "text": f"The job asks for '{k}'. Add it only if you have used it.", "needs_user_verification": True})
    return out[:40]
