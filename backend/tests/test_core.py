import pytest
import sys
from app.utils.skills import find_skills
from app.services.scoring import score, WEIGHTS, classify
from app.services import sandbox
from app.interview.engine import evaluate

def test_weights_sum_to_one(): assert abs(sum(WEIGHTS.values()) - 1) < 1e-9

def test_evidence_is_verbatim():
    t = "Built a REST API with FastAPI and Docker for 3 years."
    ev = find_skills(t)
    assert {"fastapi", "docker", "rest api"} <= set(ev) and all(e.split()[0] in t for e in ev.values())

def test_score_full_and_empty():
    full = score(["python"], {"python": "Strong Match"}, 3, 3, {"python"}, True, True, [], [])
    assert full["total"] == 100
    none = score(["python"], {"python": "Missing"}, 0, 3, set(), False, False, [], [])
    assert none["total"] == 0 and "soft" in none["excluded"]

def test_transferable():
    assert classify("react", False, {"vue": {}}, set()) == "Transferable"

def test_behavioral_star():
    q = {"type": "Behavioral", "skill": None}
    ev = evaluate(q, "When our project slipped, my task was to fix it. I built a plan and the result was 30% faster delivery.")
    assert ev["scores"]["star"] >= 75

@pytest.mark.asyncio
@pytest.mark.skipif(sys.platform != "linux", reason="Sandbox execution requires Linux")
async def test_sandbox_pass_and_timeout():
    ok = await sandbox.run_challenge("fizzbuzz", "def fizzbuzz(n):\n return [('FizzBuzz' if i%15==0 else 'Fizz' if i%3==0 else 'Buzz' if i%5==0 else str(i)) for i in range(1,n+1)]")
    assert ok["passed"] == ok["total"] == 2
    bad = await sandbox.run_challenge("fizzbuzz", "while True: pass")
    assert bad["passed"] == 0

@pytest.mark.asyncio
async def test_sandbox_fails_closed_outside_linux(monkeypatch):
    monkeypatch.setattr(sandbox.sys, "platform", "win32")
    result = await sandbox.run_challenge("fizzbuzz", "def fizzbuzz(n): return []")
    assert result == {
        "passed": 0,
        "total": 2,
        "error": "Sandboxed code execution is only supported on Linux",
    }
