import sys, os, subprocess
sys.path.insert(0, "tools")
env = dict(os.environ, PLAN_RESET="yes", PLAN_MINUTES="45")
r = subprocess.run([sys.executable, "tools/plan_sheets.py", "500"], env=env, capture_output=True, text=True)
for l in r.stdout.splitlines():
    if any(k in l for k in ("reset", "checked", "time box")): print("LOG", l[:200])
print("NPLANS", sum(1 for l in r.stdout.splitlines() if "plans:" in l))
print("ERR", r.stderr[-400:])
