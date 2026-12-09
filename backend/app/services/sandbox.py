"""Runs user Python in a separate process with CPU/memory/time limits and an empty env.
Network isolation uses `unshare -rn` when available. For production run the backend container with --network none
or move this to a dedicated runner service. User code never executes inside the FastAPI process."""
import asyncio, os, shutil, sys, tempfile

CHALLENGES = {
 "two-sum": {"title": "Two Sum", "prompt": "Write two_sum(nums, target) returning indices of two numbers adding to target.",
   "entry": "two_sum", "tests": [(([2, 7, 11, 15], 9), [0, 1]), (([3, 2, 4], 6), [1, 2])], "optimal": "O(n) with a hash map of value to index."},
 "fizzbuzz": {"title": "FizzBuzz", "prompt": "Write fizzbuzz(n) returning the list of strings for 1..n.",
   "entry": "fizzbuzz", "tests": [((3,), ["1", "2", "Fizz"]), ((5,), ["1", "2", "Fizz", "4", "Buzz"])], "optimal": "O(n) single pass."},
}

def _limits():
    import resource

    resource.setrlimit(resource.RLIMIT_CPU, (3, 3)); resource.setrlimit(resource.RLIMIT_AS, (256 * 2**20,) * 2)
    resource.setrlimit(resource.RLIMIT_NPROC, (64, 64)); os.setsid()

RUNNER = """
import json,sys
ns={}
exec(open('sol.py').read(),ns)
t=json.load(open('tests.json'))
res=[]
for args,exp in t['tests']:
    try: res.append(ns[t['entry']](*args)==exp)
    except Exception as e: res.append(False)
print(json.dumps(res))
"""

async def run_challenge(cid: str, code: str) -> dict:
    ch = CHALLENGES[cid]
    if len(code) > 20000: return {"error": "Code too long"}
    if sys.platform != "linux":
        return {"passed": 0, "total": len(ch["tests"]), "error": "Sandboxed code execution is only supported on Linux"}
    import json
    with tempfile.TemporaryDirectory() as d:
        open(f"{d}/sol.py", "w").write(code); open(f"{d}/run.py", "w").write(RUNNER)
        json.dump({"entry": ch["entry"], "tests": ch["tests"]}, open(f"{d}/tests.json", "w"))
        cmd = [sys.executable, "-I", "run.py"]
        if shutil.which("unshare"): cmd = ["unshare", "-rn"] + cmd
        p = await asyncio.create_subprocess_exec(*cmd, cwd=d, env={}, stdout=asyncio.subprocess.PIPE,
                                                 stderr=asyncio.subprocess.PIPE, preexec_fn=_limits)
        try: out, err = await asyncio.wait_for(p.communicate(), 5)
        except asyncio.TimeoutError:
            p.kill(); return {"passed": 0, "total": len(ch["tests"]), "error": "Time limit exceeded"}
    try: res = json.loads(out.decode().strip().splitlines()[-1])
    except Exception: return {"passed": 0, "total": len(ch["tests"]), "error": (err.decode()[-300:] or "Program failed")}
    return {"passed": sum(res), "total": len(res), "results": res, "optimal_hint": ch["optimal"] if not all(res) else None}
