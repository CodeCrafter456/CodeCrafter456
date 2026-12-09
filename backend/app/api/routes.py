import asyncio, datetime as dt
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from ..core.config import settings
from ..core.security import hash_pw, verify_pw, make_token
from ..database.db import get_db, SessionLocal
from ..models.models import User, Resume, Analysis, InterviewSession, AIUsage, CodingSubmission
from ..services.parser import extract_text, ParseError
from ..services.improve import suggestions
from ..services import sandbox
from ..agents import pipeline
from ..interview import engine
from ..providers.manager import AIProviderManager, SearchProviderManager
from .deps import current_user

r = APIRouter(prefix="/api")

# ---------- auth ----------
class Reg(BaseModel):
    email: EmailStr; password: str = Field(min_length=8, max_length=128); consent_ai: bool = False
@r.post("/auth/register", status_code=201)
async def register(b: Reg, db: AsyncSession = Depends(get_db)):
    if (await db.execute(select(User).where(User.email == b.email.lower()))).scalar():
        raise HTTPException(409, "An account with this email already exists")
    u = User(email=b.email.lower(), password_hash=hash_pw(b.password), consent_ai=b.consent_ai)
    db.add(u); await db.commit(); return {"token": make_token(u.id)}
class Login(BaseModel): email: EmailStr; password: str
@r.post("/auth/login")
async def login(b: Login, db: AsyncSession = Depends(get_db)):
    u = (await db.execute(select(User).where(User.email == b.email.lower()))).scalar()
    if not u or not verify_pw(b.password, u.password_hash): raise HTTPException(401, "Email or password is wrong")
    return {"token": make_token(u.id)}
@r.post("/auth/logout", status_code=204)
async def logout(): return None  # stateless JWT: client discards token
@r.get("/auth/me")
async def me(u: User = Depends(current_user)):
    return {"id": u.id, "email": u.email, "consent_ai": u.consent_ai,
            "providers": {"gemini": bool(settings.gemini_api_key and settings.gemini_model), "grok": bool(settings.xai_api_key and settings.grok_model)},
            "demo_mode": settings.demo_mode}
class SettingsPatch(BaseModel): consent_ai: bool
@r.get("/settings")
async def get_settings(u: User = Depends(current_user)): return await me(u)
@r.patch("/settings")
async def patch_settings(b: SettingsPatch, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    u.consent_ai = b.consent_ai; await db.commit(); return await me(u)
@r.delete("/settings/account", status_code=204)
async def delete_account(u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    for m in (InterviewSession, Analysis, Resume, CodingSubmission): await db.execute(delete(m).where(m.user_id == u.id))
    await db.delete(u); await db.commit()

# ---------- resumes ----------
@r.post("/resumes/upload", status_code=201)
async def upload(file: UploadFile = File(...), u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    data = await file.read()
    if len(data) > settings.max_upload_mb * 2**20: raise HTTPException(413, f"File is over {settings.max_upload_mb} MB")
    try: text = extract_text(file.filename or "resume", data)
    except ParseError as e: raise HTTPException(422, str(e))
    rs = Resume(user_id=u.id, filename=(file.filename or "resume")[:200], text=text); db.add(rs); await db.commit()
    return {"id": rs.id, "filename": rs.filename, "chars": len(text)}
@r.get("/resumes")
async def list_resumes(u: User = Depends(current_user), db: AsyncSession = Depends(get_db), skip: int = 0, limit: int = 20):
    rows = (await db.execute(select(Resume).where(Resume.user_id == u.id).order_by(Resume.id.desc()).offset(skip).limit(min(limit, 50)))).scalars()
    return [{"id": x.id, "filename": x.filename, "created_at": x.created_at} for x in rows]
async def _own(db, model, id, uid):
    o = await db.get(model, id)
    if not o or o.user_id != uid: raise HTTPException(404, "Not found")
    return o
@r.delete("/resumes/{id}", status_code=204)
async def del_resume(id: int, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    await db.delete(await _own(db, Resume, id, u.id)); await db.commit()

# ---------- analysis ----------
class Start(BaseModel):
    resume_id: int; title: str = Field(min_length=2, max_length=120); jd_text: str = Field(min_length=40, max_length=20000)
    level: str = "junior"; location: str = ""; company: str = ""; daily_hours: float = Field(2, ge=0.5, le=12)
async def _job(aid: int, uid: int, consent: bool, b: Start):
    async with SessionLocal() as db:
        a = await db.get(Analysis, aid); rs = await db.get(Resume, a.resume_id)
        ai, search = AIProviderManager(), SearchProviderManager()
        if not consent: ai.providers = {}; search.providers = {}   # no consent: nothing leaves the server
        async def step(name):
            a.progress = [*a.progress, {"agent": name, "at": dt.datetime.now(dt.timezone.utc).isoformat()}]; await db.commit()
        try:
            a.result = await pipeline.run_all(rs.text, b.title, b.jd_text, b.level, b.location, b.company, ai, search, b.daily_hours, step)
            a.result["ai_mode"] = "live" if (ai.available() or search.available()) else "local-only (no AI keys or no consent)"
            a.status = "done"
        except Exception as e:
            a.status, a.error = "failed", str(e) if isinstance(e, ValueError) else "Analysis failed. Try again."
        for x in ai.usage + search.usage: db.add(AIUsage(user_id=uid, **x))
        await db.commit()
@r.post("/analysis/start", status_code=202)
async def start(b: Start, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    await _own(db, Resume, b.resume_id, u.id)
    a = Analysis(user_id=u.id, resume_id=b.resume_id, target=b.model_dump(exclude={"jd_text"}))
    db.add(a); await db.commit()
    asyncio.create_task(_job(a.id, u.id, u.consent_ai, b)); return {"id": a.id}
@r.get("/analysis/{id}")
async def get_analysis(id: int, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    a = await _own(db, Analysis, id, u.id)
    return {"id": a.id, "status": a.status, "progress": a.progress, "error": a.error, "result": a.result, "target": a.target}
@r.get("/analysis/{id}/progress")
async def progress(id: int, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    a = await _own(db, Analysis, id, u.id); return {"status": a.status, "progress": a.progress}
@r.get("/analysis/{id}/report")
async def report(id: int, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return await get_analysis(id, u, db)

# ---------- resume improvement ----------
@r.post("/resume/improve")
async def improve(analysis_id: int, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    a = await _own(db, Analysis, analysis_id, u.id); rs = await db.get(Resume, a.resume_id)
    if a.status != "done": raise HTTPException(409, "Analysis is not finished")
    miss = [k for k, v in a.result["gap"]["skills"].items() if v["class"] == "Missing" and v["required"]]
    from ..services.parser import split_sections
    return suggestions(rs.text, split_sections(rs.text).get("experience", ""), a.result["resume"]["missing_sections"], miss)

# ---------- interview ----------
class IStart(BaseModel): analysis_id: int; difficulty: str = "Intermediate"; mode: str = "Full Mixed"
@r.post("/interview/start", status_code=201)
async def i_start(b: IStart, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    a = await _own(db, Analysis, b.analysis_id, u.id); rs = await db.get(Resume, a.resume_id)
    if a.status != "done": raise HTTPException(409, "Finish an analysis first")
    from ..services.parser import split_sections
    qs = engine.build_questions(a.result["job"]["title"], a.result["gap"], split_sections(rs.text).get("projects", ""), b.mode)
    s = InterviewSession(user_id=u.id, analysis_id=a.id, difficulty=b.difficulty, mode=b.mode, questions=qs)
    db.add(s); await db.commit(); return {"id": s.id, "question": qs[0], "index": 0, "total": len(qs)}
class Ans(BaseModel): answer: str = Field(min_length=1, max_length=6000)
@r.post("/interview/{id}/answer")
async def i_answer(id: int, b: Ans, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    s = await _own(db, InterviewSession, id, u.id); i = len(s.answers)
    if s.status != "active" or i >= len(s.questions): raise HTTPException(409, "Interview is finished")
    ev = engine.evaluate(s.questions[i], b.answer)
    lv = engine.LEVELS.index(s.difficulty); lv = min(2, lv + 1) if ev["total"] >= 75 else max(0, lv - 1) if ev["total"] < 40 else lv
    s.difficulty = engine.LEVELS[lv]
    ev["follow_up"] = ("What would break first if this had 10x the users or data?" if ev["total"] >= 75 else "Can you give one concrete example from your own work?")
    s.answers = [*s.answers, {"answer": b.answer, **ev}]; await db.commit(); return ev
@r.post("/interview/{id}/next-question")
async def i_next(id: int, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    s = await _own(db, InterviewSession, id, u.id); i = len(s.answers)
    if i >= len(s.questions): return {"done": True}
    return {"done": False, "question": s.questions[i], "index": i, "total": len(s.questions), "difficulty": s.difficulty}
@r.post("/interview/{id}/end")
async def i_end(id: int, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    s = await _own(db, InterviewSession, id, u.id); s.status = "ended"; await db.commit(); return {"ok": True}
@r.get("/interview/{id}/report")
async def i_report(id: int, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    s = await _own(db, InterviewSession, id, u.id)
    rows = [{"question": q["text"], "type": q["type"], **a} for q, a in zip(s.questions, s.answers)]
    cats: dict = {}
    for x in rows: cats.setdefault(x["type"], []).append(x["total"])
    tot = round(sum(x["total"] for x in rows) / len(rows), 1) if rows else 0
    return {"total": tot, "by_type": {k: round(sum(v) / len(v), 1) for k, v in cats.items()},
            "strongest": max(rows, key=lambda x: x["total"], default=None), "weakest": min(rows, key=lambda x: x["total"], default=None),
            "answers": rows, "method": "heuristic scoring; does not verify factual correctness unless an LLM evaluator is wired in"}

# ---------- coding ----------
@r.get("/coding/challenges")
async def challenges(u: User = Depends(current_user)):
    return [{"id": k, "title": v["title"], "prompt": v["prompt"]} for k, v in sandbox.CHALLENGES.items()]
class Sub(BaseModel): challenge_id: str; code: str
@r.post("/coding/submit")
async def submit(b: Sub, u: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if b.challenge_id not in sandbox.CHALLENGES: raise HTTPException(404, "Unknown challenge")
    res = await sandbox.run_challenge(b.challenge_id, b.code)
    db.add(CodingSubmission(user_id=u.id, challenge_id=b.challenge_id, code=b.code, passed=res.get("passed", 0), total=res.get("total", 0)))
    await db.commit(); return res
