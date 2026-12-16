"""Probe: State College collector run (writes only inside the runner)."""
import subprocess, sys, json
subprocess.run([sys.executable, "collectors/pagewatch.py", "state-college-centre"])
print("H", json.load(open("data/state-college-centre/health.json"))[-1])
