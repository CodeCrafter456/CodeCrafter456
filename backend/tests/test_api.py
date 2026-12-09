import os, time, tempfile
os.environ["DATABASE_URL"] = f"sqlite+aiosqlite:///{tempfile.mkdtemp()}/t.db"
from fastapi.testclient import TestClient
from app.main import app

RESUME = b"""Jane Dev
jane@example.com
Summary
Backend developer, 3 years experience.
Experience
Backend Developer 2021 - 2024
- Built REST API services with Python and FastAPI, deployed with Docker.
Projects
Job tracker: Python, PostgreSQL, Docker
Skills
Python, SQL, Docker, Git
Education
B.Tech Computer Science
"""
JD = "We need a backend engineer with Python, FastAPI, Kubernetes and AWS. Nice to have: Redis. 2 years experience. Strong communication."

def test_full_flow_and_isolation():
    with TestClient(app) as c:
        t = c.post("/api/auth/register", json={"email": "a@x.com", "password": "password1"}).json()["token"]
        h = {"Authorization": f"Bearer {t}"}
        assert c.get("/api/resumes").status_code == 401
        bad = c.post("/api/resumes/upload", files={"file": ("x.pdf", b"not a pdf")}, headers=h); assert bad.status_code == 422
        rid = c.post("/api/resumes/upload", files={"file": ("r.txt", RESUME)}, headers=h).json()["id"]
        aid = c.post("/api/analysis/start", headers=h, json={"resume_id": rid, "title": "Backend Engineer", "jd_text": JD, "level": "mid"}).json()["id"]
        for _ in range(40):
            a = c.get(f"/api/analysis/{aid}", headers=h).json()
            if a["status"] != "running": break
            time.sleep(.25)
        assert a["status"] == "done", a
        sk = a["result"]["gap"]["skills"]
        assert sk["python"]["class"] == "Strong Match"
        assert sk["aws"]["class"] in ("Missing", "Transferable") and 0 < a["result"]["gap"]["score"]["total"] < 100
        assert a["result"]["research"]["status"] == "stored_knowledge"
        s = c.post("/api/interview/start", headers=h, json={"analysis_id": aid}).json()
        ev = c.post(f"/api/interview/{s['id']}/answer", headers=h, json={"answer": "I would use it because of trade-offs, for example in scale."}).json()
        assert 0 <= ev["total"] <= 100
        assert c.get(f"/api/interview/{s['id']}/report", headers=h).json()["total"] >= 0
        t2 = c.post("/api/auth/register", json={"email": "b@x.com", "password": "password1"}).json()["token"]
        assert c.get(f"/api/analysis/{aid}", headers={"Authorization": f"Bearer {t2}"}).status_code == 404
