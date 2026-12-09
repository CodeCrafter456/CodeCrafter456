"""Pluggable AI + search providers. Model IDs come from env, never hardcoded.
Endpoints follow each vendor's public REST API; confirm against current docs before production."""
import asyncio, json, re, time
import httpx
from ..core.config import settings

class ProviderError(Exception): pass

async def _post(url, headers, body, tries=3, timeout=60):
    err = None
    for i in range(tries):
        try:
            async with httpx.AsyncClient(timeout=timeout) as c:
                r = await c.post(url, headers=headers, json=body)
            if r.status_code == 429 or r.status_code >= 500:
                err = f"HTTP {r.status_code}"; await asyncio.sleep(2 ** i); continue
            r.raise_for_status(); return r.json()
        except httpx.HTTPError as e:
            err = type(e).__name__; await asyncio.sleep(2 ** i)
    raise ProviderError(f"request failed ({err})")  # never include keys/payloads

class GeminiProvider:
    name = "gemini"
    def ready(self): return bool(settings.gemini_api_key and settings.gemini_model)
    async def generate(self, prompt, json_out=False, search=False):
        body = {"contents": [{"parts": [{"text": prompt}]}]}
        if search: body["tools"] = [{"google_search": {}}]
        elif json_out: body["generationConfig"] = {"responseMimeType": "application/json"}
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
        d = await _post(url, {"x-goog-api-key": settings.gemini_api_key}, body)
        cand = d["candidates"][0]
        text = "".join(p.get("text", "") for p in cand["content"]["parts"])
        srcs = [{"title": g["web"].get("title", ""), "url": g["web"]["uri"]}
                for g in cand.get("groundingMetadata", {}).get("groundingChunks", []) if "web" in g]
        return {"text": text, "sources": srcs}

class GrokProvider:
    name = "grok"
    def ready(self): return bool(settings.xai_api_key and settings.grok_model)
    async def generate(self, prompt, json_out=False, search=False):
        h = {"Authorization": f"Bearer {settings.xai_api_key}"}
        if search:
            d = await _post("https://api.x.ai/v1/responses", h,
                            {"model": settings.grok_model, "input": prompt, "tools": [{"type": "web_search"}]})
            text, srcs = "", []
            for o in d.get("output", []):
                for c in o.get("content", []) if o.get("type") == "message" else []:
                    text += c.get("text", "")
                    srcs += [{"title": a.get("title", ""), "url": a["url"]} for a in c.get("annotations", []) if a.get("url")]
            return {"text": text, "sources": srcs}
        d = await _post("https://api.x.ai/v1/chat/completions", h,
                        {"model": settings.grok_model, "messages": [{"role": "user", "content": prompt}]})
        return {"text": d["choices"][0]["message"]["content"], "sources": []}

class AIProviderManager:
    def __init__(self):
        self.providers = {"gemini": GeminiProvider(), "grok": GrokProvider()}
        self.usage: list[dict] = []
    def available(self):
        order = sorted(self.providers.values(), key=lambda p: p.name != settings.primary_provider)
        return [p for p in order if p.ready()]
    async def _call(self, p, purpose, **kw):
        t = time.time(); ok = False
        try: r = await p.generate(**kw); ok = True; return r
        finally: self.usage.append({"provider": p.name, "purpose": purpose, "ok": ok, "latency_ms": (time.time() - t) * 1000})
    async def generate(self, prompt, purpose, json_out=False):
        """Primary -> fallback. Returns parsed JSON when json_out. None if no provider works."""
        for p in self.available():
            try:
                r = await self._call(p, purpose, prompt=prompt, json_out=json_out)
                if not json_out: return r["text"]
                m = re.search(r"\{.*\}|\[.*\]", r["text"], re.S)
                return json.loads(m.group(0)) if m else None
            except (ProviderError, KeyError, json.JSONDecodeError, IndexError):
                continue
        return None

class SearchProviderManager(AIProviderManager):
    async def research(self, query):
        """Runs every ready provider in parallel. status: full | partial | stored_knowledge."""
        ps = self.available()
        if not ps: return {"status": "stored_knowledge", "findings": [], "sources": [], "failed": []}
        res = await asyncio.gather(*[self._call(p, "research", prompt=query, search=True) for p in ps], return_exceptions=True)
        findings, sources, failed = [], [], []
        for p, r in zip(ps, res):
            if isinstance(r, Exception): failed.append(p.name); continue
            findings.append({"provider": p.name, "text": r["text"]}); sources += [{**s, "provider": p.name} for s in r["sources"]]
        status = "stored_knowledge" if not findings else "full" if len(findings) == len(self.providers) else "partial"
        return {"status": status, "findings": findings, "sources": sources, "failed": failed}
