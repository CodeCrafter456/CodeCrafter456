import re
# name -> (category, aliases, family used for "Transferable" matching)
SKILLS = {
 "python": ("language", ["python"], "py"), "java": ("language", ["java"], "jvm"),
 "javascript": ("language", ["javascript", "js", "es6"], "js"), "typescript": ("language", ["typescript"], "js"),
 "sql": ("language", ["sql", "mysql", "postgresql", "postgres", "sqlite"], "sql"),
 "react": ("framework", ["react", "reactjs", "react.js"], "fe-fw"), "vue": ("framework", ["vue", "vue.js"], "fe-fw"),
 "angular": ("framework", ["angular"], "fe-fw"), "node.js": ("framework", ["node.js", "nodejs"], "js-be"),
 "express": ("framework", ["express", "express.js"], "js-be"),
 "fastapi": ("framework", ["fastapi"], "py-web"), "django": ("framework", ["django"], "py-web"),
 "flask": ("framework", ["flask"], "py-web"), "spring boot": ("framework", ["spring boot", "spring"], "jvm"),
 "html": ("language", ["html", "html5"], "web"), "css": ("language", ["css", "css3"], "web"),
 "tailwind": ("tool", ["tailwind", "tailwindcss"], "web"),
 "docker": ("tool", ["docker"], "devops"), "kubernetes": ("tool", ["kubernetes", "k8s"], "devops"),
 "aws": ("tool", ["aws", "amazon web services"], "cloud"), "azure": ("tool", ["azure"], "cloud"),
 "gcp": ("tool", ["gcp", "google cloud"], "cloud"), "git": ("tool", ["git", "github", "gitlab"], "vcs"),
 "linux": ("tool", ["linux"], "os"), "ci/cd": ("tool", ["ci/cd", "jenkins", "github actions"], "devops"),
 "terraform": ("tool", ["terraform"], "devops"),
 "pandas": ("library", ["pandas"], "ds"), "numpy": ("library", ["numpy"], "ds"),
 "scikit-learn": ("library", ["scikit-learn", "sklearn"], "ml"), "tensorflow": ("library", ["tensorflow"], "dl"),
 "pytorch": ("library", ["pytorch"], "dl"), "machine learning": ("domain", ["machine learning", "ml"], "ml"),
 "nlp": ("domain", ["nlp", "natural language processing"], "ml"),
 "power bi": ("tool", ["power bi", "powerbi"], "bi"), "tableau": ("tool", ["tableau"], "bi"),
 "excel": ("tool", ["excel"], "bi"), "mongodb": ("tool", ["mongodb"], "nosql"), "redis": ("tool", ["redis"], "nosql"),
 "rest api": ("domain", ["rest api", "rest apis", "restful"], "api"), "graphql": ("domain", ["graphql"], "api"),
 "data structures": ("domain", ["data structures", "algorithms", "dsa"], "cs"),
 "cybersecurity": ("domain", ["cybersecurity", "penetration testing", "owasp"], "sec"),
}
SOFT = ["communication", "leadership", "teamwork", "collaboration", "problem solving", "mentoring", "ownership", "adaptability"]

def _rx(alias): return re.compile(rf"(?<![\w.+#]){re.escape(alias)}(?![\w+#])", re.I)
_RX = {k: [_rx(a) for a in v[1]] for k, v in SKILLS.items()}

def find_skills(text: str) -> dict[str, str]:
    """skill -> evidence snippet (verbatim from text)."""
    out = {}
    for k, rxs in _RX.items():
        for rx in rxs:
            m = rx.search(text)
            if m:
                s, e = max(0, m.start() - 70), min(len(text), m.end() + 70)
                out[k] = " ".join(text[s:e].split()); break
    return out

def find_soft(text: str) -> list[str]:
    low = text.lower(); return [s for s in SOFT if s in low]
