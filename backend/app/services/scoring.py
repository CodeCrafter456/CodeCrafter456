"""Deterministic scoring. No LLM involved. Score is a fit estimate, NOT a hiring probability."""
import re
from ..utils.skills import SKILLS

WEIGHTS = {"technical": .40, "experience": .20, "projects": .15, "education": .10, "tools_domain": .10, "soft": .05}
LEVEL_YEARS = {"intern": 0, "junior": 1, "mid": 3, "senior": 6}

def classify(skill: str, in_skills_only: bool, resume_skills: dict, in_exp_proj: set) -> str:
    if skill in resume_skills:
        return "Strong Match" if skill in in_exp_proj else "Partial"
    fam = SKILLS[skill][2]
    if any(SKILLS[s][2] == fam for s in resume_skills): return "Transferable"
    return "Missing"

def years_from(text: str) -> float:
    ys = [int(x) for x in re.findall(r"(\d{1,2})\+?\s*(?:years|yrs)", text, re.I)]
    span = 0
    for a, b in re.findall(r"((?:19|20)\d\d)\s*(?:-|–|to)\s*((?:19|20)\d\d|present|current)", text, re.I):
        end = 2026 if b.lower() in ("present", "current") else int(b)
        span += max(0, end - int(a))
    return float(max(max(ys, default=0), span))

def score(required: list[str], classes: dict[str, str], resume_years: float, need_years: float,
          project_skills: set, has_degree: bool, has_edu: bool, soft_req: list[str], soft_have: list[str]) -> dict:
    val = {"Strong Match": 1, "Partial": .6, "Transferable": .4, "Missing": 0, "Needs Verification": .3, "Outdated": .3}
    comp = {}
    comp["technical"] = sum(val[classes[s]] for s in required) / len(required) if required else None
    tools = [s for s in required if SKILLS[s][0] in ("tool", "domain")]
    comp["tools_domain"] = sum(val[classes[s]] for s in tools) / len(tools) if tools else None
    comp["experience"] = min(resume_years / need_years, 1) if need_years else None
    comp["projects"] = len([s for s in required if s in project_skills]) / len(required) if required else None
    comp["education"] = 1.0 if has_degree else .5 if has_edu else 0.0
    comp["soft"] = len(set(soft_req) & set(soft_have)) / len(soft_req) if soft_req else None
    used = {k: v for k, v in comp.items() if v is not None}
    wsum = sum(WEIGHTS[k] for k in used)  # components with no basis are excluded and weights renormalised
    total = round(100 * sum(WEIGHTS[k] * v for k, v in used.items()) / wsum, 1) if wsum else 0.0
    return {"total": total, "components": {k: (None if v is None else round(v * 100, 1)) for k, v in comp.items()},
            "weights": WEIGHTS, "excluded": [k for k, v in comp.items() if v is None],
            "note": "Fit estimate against this job description. Not a hiring probability."}
