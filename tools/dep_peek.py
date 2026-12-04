"""Dry run: CivicClerk connector for Muhlenberg at 24 months (collect only; nothing loaded, no AI)."""
import os, subprocess, sys
os.environ["LOOKBACK_DAYS"] = "730"
subprocess.run([sys.executable, "-u", "collectors/civicclerk.py", "muhlenberg-berks"])
