"""Dry run: 5 Berks corridor towns at 24 months (collect only; nothing loaded, no AI)."""
import os, subprocess, sys
os.environ["LOOKBACK_DAYS"] = "730"
subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "tilden-berks", "caernarvon-berks", "upper-bern-berks", "west-reading-berks", "ontelaunee-berks"])
