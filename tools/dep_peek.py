"""Dry run: 11 new page-watcher towns (collect only; nothing loaded, no AI)."""
import subprocess, sys
subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "horsham-montgomery", "plymouth-montgomery", "bensalem-bucks", "york-city-york",
                "west-manchester-york", "dover-york", "windsor-york", "penn-york", "newberry-york", "conewago-york", "east-manchester-york"])
