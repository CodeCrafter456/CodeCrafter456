import re
from ..utils.skills import SKILLS
LEVELS = ["Beginner", "Intermediate", "Advanced"]
FILLER = re.compile(r"\b(basically|actually|you know|kind of|sort of|very much|literally)\b", re.I)

def build_questions(role, gap, projects_text, mode, n=8):
    qs = []
    weak = [k for k, v in gap["skills"].items() if v["class"] != "Strong Match"][:4]
    strong = [k for k, v in gap["skills"].items() if v["class"] == "Strong Match"][:3]
    for k in weak + strong:
        qs.append({"type": "Technical", "skill": k, "text": f"Explain {k} to a teammate and describe a case where you would choose it for a {role} project. What are its trade-offs?"})
    for line in [l.strip() for l in projects_text.splitlines() if 8 < len(l.strip()) < 80][:2]:
        qs.append({"type": "Project", "skill": None, "text": f"Walk me through this project from your resume: \"{line}\". What was your part and what would you change?"})
    qs += [{"type": "Behavioral", "skill": None, "text": "Tell me about a time you had to learn something difficult quickly. What was the situation, what did you do, and what was the result?"},
           {"type": "Behavioral", "skill": None, "text": "Describe a disagreement with a teammate and how you resolved it."},
           {"type": "HR", "skill": None, "text": f"Why are you interested in the {role} role?"}]
    want = {"HR": {"HR"}, "Technical": {"Technical"}, "Behavioral": {"Behavioral"}, "Project": {"Project"}}.get(mode)
    qs = [q for q in qs if not want or q["type"] in want] or qs
    return qs[:n]

def evaluate(q, answer):
    """Heuristic evaluator used when no LLM is configured. It does NOT verify factual correctness."""
    w = re.findall(r"\w+", answer.lower()); n = len(w)
    sent = max(1, len(re.findall(r"[.!?]", answer)))
    fill = len(FILLER.findall(answer)) / max(n, 1)
    rel = 100.0 if not q.get("skill") else min(100, 40 + 60 * (q["skill"].split()[0].lower() in answer.lower()))
    comp = min(100, n / 120 * 100)
    clarity = max(0, min(100, 100 - abs(n / sent - 18) * 3))
    depth = min(100, 20 * len(re.findall(r"\b(because|trade-?off|for example|e\.g\.|instead|however|complexity|scale)\b", answer, re.I)) + 20)
    star = None
    if q["type"] == "Behavioral":
        parts = {"situation": r"\b(when|situation|context|project)\b", "task": r"\b(task|goal|responsib|needed to)\b",
                 "action": r"\b(i (built|did|led|decided|wrote|created|asked|organi[sz]ed)|my role)\b", "result": r"\b(result|outcome|reduced|increased|improved|learned|\d+%)\b"}
        hit = {k: bool(re.search(p, answer, re.I)) for k, p in parts.items()}; star = {"parts": hit, "score": 25 * sum(hit.values())}
    sc = {"relevance": rel, "completeness": comp, "clarity": clarity, "practical_depth": depth}
    if star: sc["star"] = star["score"]
    total = round(sum(sc.values()) / len(sc) - fill * 100, 1); total = max(0, min(100, total))
    tips = []
    if n < 40: tips.append("Answer is short. Add a concrete example.")
    if fill > .03: tips.append("Cut filler words.")
    if star and star["score"] < 100: tips.append("Missing STAR parts: " + ", ".join(k for k, v in star["parts"].items() if not v))
    return {"total": total, "scores": {k: round(v, 1) for k, v in sc.items()}, "tips": tips, "method": "heuristic"}
