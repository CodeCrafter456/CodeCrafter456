import datetime as dt, re, json
from ..utils.skills import SKILLS, find_skills, find_soft
from ..services.parser import split_sections
from ..services.scoring import classify, score, years_from, LEVEL_YEARS
from ..providers.manager import AIProviderManager, SearchProviderManager

def _norm(s): return " ".join(s.lower().split())

async def resume_agent(text: str, ai: AIProviderManager | None) -> dict:
    sec = split_sections(text)
    found = {k: {"evidence": v, "provenance": "[RESUME_FACT]", "confidence": 0.9} for k, v in find_skills(text).items()}
    if ai and ai.available():  # optional semantic pass; every claim must quote the resume or it is demoted
        r = await ai.generate('Return JSON {"skills":[{"name":str,"evidence":str}]}. Only skills present in this resume; '
                              'evidence must be a verbatim quote.\n\n' + text[:12000], "resume_extraction", json_out=True)
        for s in (r or {}).get("skills", []) if isinstance(r, dict) else []:
            n, ev = str(s.get("name", "")).lower(), str(s.get("evidence", ""))
            if n and n not in found:
                ok = _norm(ev) in _norm(text) and len(ev) > 5
                found[n] = {"evidence": ev if ok else "", "provenance": "[RESUME_FACT]" if ok else "[INFERRED/UNVERIFIED]", "confidence": .75 if ok else .3}
    email = re.search(r"[\w.+-]+@[\w-]+\.[\w.]+", text)
    return {"skills": found, "email": email.group(0) if email else None, "years": years_from(sec.get("experience", text)),
            "sections": list(sec), "soft": find_soft(text),
            "missing_sections": [s for s in ("summary", "education", "experience", "projects", "skills") if s not in sec],
            "projects_text": sec.get("projects", ""), "exp_text": sec.get("experience", ""),
            "has_education": "education" in sec, "has_degree": bool(re.search(r"b\.?tech|b\.?e\b|bachelor|b\.?sc|master|m\.?tech|m\.?sc|mba|phd", text, re.I))}

def job_agent(title: str, jd: str, level: str) -> dict:
    found = find_skills(jd)
    pref_rx = re.compile(r"prefer|nice to have|bonus|plus|good to have", re.I)
    pref = {k for k in found if any(pref_rx.search(l) and k in find_skills(l) for l in re.split(r"(?<=[.!?])\s+|\n", jd))}
    m = re.search(r"(\d{1,2})\+?\s*(?:years|yrs)", jd, re.I)
    need = float(m.group(1)) if m else float(LEVEL_YEARS.get(level, 1))
    return {"title": title, "required": [k for k in found if k not in pref], "preferred": sorted(pref),
            "years_required": need, "soft": find_soft(jd), "provenance": "user-provided job description"}

async def research_agent(job: dict, level: str, location: str, search: SearchProviderManager) -> dict:
    # privacy: only role / skills / level / location leave the server, never resume text
    q = (f"Current job market for '{job['title']}' ({level}) {('in ' + location) if location else ''}. "
         f"Key skills: {', '.join(job['required'][:10])}. List the most frequently required skills, tools, certifications, "
         "and recent hiring trends, citing sources with dates.")
    r = await search.research(q)
    now = dt.date.today().isoformat()
    r["sources"] = [{**s, "retrieved": now, "date": None, "flag": "undated: verify before relying"} for s in r["sources"]]
    r["provenance"] = "[WEB_RESEARCH]" if r["findings"] else "[INFERRED/UNVERIFIED]"
    return r

def gap_agent(res: dict, job: dict, level: str) -> dict:
    exp_proj = set(find_skills(res["exp_text"] + "\n" + res["projects_text"]))
    rs = res["skills"]
    skills = {}
    for s in job["required"] + job["preferred"]:
        c = classify(s, False, rs, exp_proj)
        if c == "Partial" and rs[s]["provenance"] != "[RESUME_FACT]": c = "Needs Verification"
        skills[s] = {"class": c, "required": s in job["required"], "resume_evidence": rs.get(s, {}).get("evidence", ""),
                     "category": SKILLS[s][0]}
    sc = score(job["required"], {k: v["class"] for k, v in skills.items()}, res["years"], job["years_required"],
               set(find_skills(res["projects_text"])), res["has_degree"], res["has_education"], job["soft"], res["soft"])
    gaps = []
    if res["years"] < job["years_required"]: gaps.append(f"Experience: resume shows ~{res['years']:.0f} yrs, role asks {job['years_required']:.0f}")
    if not res["projects_text"]: gaps.append("No projects section found")
    return {"skills": skills, "score": sc, "gaps": gaps}

def roadmap(gap: dict, research: dict, hours: float) -> dict:
    todo = [k for k, v in gap["skills"].items() if v["class"] in ("Missing", "Partial", "Needs Verification", "Transferable")]
    todo.sort(key=lambda k: (not gap["skills"][k]["required"], gap["skills"][k]["class"] != "Missing"))
    plan = {"7": [], "30": [], "60": [], "90": []}
    for i, k in enumerate(todo):
        bucket = ["7", "30", "60", "90"][min(3, i * 4 // max(len(todo), 1))]
        res = [s for s in research.get("sources", []) if k.split()[0] in (s["title"] + s["url"]).lower()][:2]
        plan[bucket].append({"skill": k, "hours_est": round(hours * 5, 1),
                             "task": f"Build a small project using {k}, then add it to your resume with real results",
                             "resources": [{"name": s["title"], "url": s["url"], "verified_date": s["retrieved"]} for s in res]})
    return {"daily_hours": hours, "plan": plan, "note": "Resources appear only when found by live research. Cost is not verified."}

async def run_all(res_text, title, jd, level, location, company, ai, search, hours, step):
    await step("resume_understanding"); res = await resume_agent(res_text, ai)
    await step("job_understanding"); job = job_agent(title, jd, level)
    if not job["required"]: raise ValueError("No recognised skills in the job description. Paste the full JD text.")
    await step("industry_research"); rsch = await research_agent(job, level, location, search)
    await step("skill_gap"); gap = gap_agent(res, job, level)
    await step("learning_roadmap"); rm = roadmap(gap, rsch, hours)
    return {"resume": {k: v for k, v in res.items() if k not in ("projects_text", "exp_text")}, "job": job,
            "research": rsch, "gap": gap, "roadmap": rm}
