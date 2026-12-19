"""Probe: test-run the page watcher on Cranberry Township (nothing is committed from here)."""
import os, subprocess
os.environ["LOOKBACK_DAYS"] = "120"
subprocess.run(["python", "-u", "collectors/pagewatch.py", "cranberry-butler"])
