"""Probe: run the page collector for the newly configured sites (writes only inside the runner)."""
import subprocess, sys, json, os
keys = ["adams-county", "lock-haven-clinton", "north-coventry-chester"]
subprocess.run([sys.executable, "collectors/pagewatch.py", *keys], env=dict(os.environ, LOOKBACK_DAYS="190"))
for k in keys:
    p = f"data/{k}/health.json"
    print("H", k, json.load(open(p))[-1] if os.path.exists(p) else None)
