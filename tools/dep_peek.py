"""Probe: run the real collector on East Coventry + North Heidelberg."""
import subprocess, sys
print(subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "east-coventry-chester", "north-heidelberg-berks"],
                     capture_output=True, text=True, timeout=1500).stdout[-6000:])
import json
for k in ("east-coventry-chester", "north-heidelberg-berks"):
    print("HEALTH", k, json.load(open(f"data/{k}/health.json"))[-1])
