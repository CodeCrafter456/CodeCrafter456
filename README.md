# CareerIQ

Resume analysis, skill-gap scoring, live market research, roadmap, and mock interviews.

## Run (local, free)
```
cd backend && cp ../.env.example .env && pip install -r requirements.txt
uvicorn app.main:app --reload          # API on :8000, docs at /docs
cd ../frontend && npm install && npm run dev   # UI on :5173
cd ../backend && pytest                # 7 tests
```
Works with **no API keys** (local-only mode: vocabulary-based extraction, deterministic scoring, template questions,
heuristic answer scoring; research reports `stored_knowledge`). Add `GEMINI_API_KEY`+`GEMINI_MODEL` and/or
`XAI_API_KEY`+`GROK_MODEL` to `.env` for live search grounding and semantic extraction. Look up current model IDs in the
official Gemini and xAI docs and check the REST endpoints in `providers/manager.py`; I could not verify them live.
AI is only used when the user ticks consent at registration. Only role, skills, level, location go to search; never resume text.

## What is implemented
Auth (bcrypt, JWT), upload (PDF/DOCX/TXT, OCR fallback if tesseract exists), skill extraction with verbatim evidence,
JD parsing, weighted 0-100 fit score (40/20/15/10/10/5, unscored parts excluded and re-weighted), skill classes
(Strong, Partial, Transferable, Needs Verification, Missing), dual-provider research with partial/stored fallback,
7/30/60/90 roadmap (resources only from live sources), resume suggestions, mock interview with adaptive difficulty,
STAR check, report, Python sandbox (rlimits, empty env, `unshare -rn` when present), delete-account.

## Not implemented yet (be honest)
Dedicated pages for dashboard, career recommendations/comparator, industry research, resume builder diff/export, settings;
Redis/Celery (analysis uses an in-process asyncio task); Alembic migrations (tables created at startup; 6 of 23 tables);
refresh-token rotation, rate limiting, CSRF, malware scan; Tailwind/shadcn/Recharts/TanStack (plain CSS used);
voice input; SQL/DSA challenge types beyond 2 Python ones; LLM-based answer evaluation and dual-model comparison;
frontend tests; the 20-flow acceptance suite. The sandbox is not a full jail: run it in a network-less container in production.
