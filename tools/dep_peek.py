import sys, os, subprocess
sys.path.insert(0, "tools")
env = dict(os.environ, PLAN_RESET="yes", PLAN_MINUTES="47")
r = subprocess.run([sys.executable, "tools/plan_sheets.py", "520"], env=env, capture_output=True, text=True)
for l in r.stdout.splitlines():
    if any(k in l for k in ("reset", "checked", "time box", "plan matching")): print("LOG", l[:200])
print("ERR", r.stderr[-400:])
