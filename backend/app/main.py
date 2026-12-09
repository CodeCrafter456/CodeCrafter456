from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from .core.config import settings
from .database.db import init_db
from .api.routes import r

@asynccontextmanager
async def life(app): await init_db(); yield

app = FastAPI(title="CareerIQ", lifespan=life)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins.split(","), allow_methods=["*"], allow_headers=["*"])

@app.middleware("http")
async def headers(req, call_next):
    resp = await call_next(req)
    resp.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer"})
    return resp

app.include_router(r)
@app.get("/health")
async def health(): return {"ok": True, "demo_mode": settings.demo_mode}
