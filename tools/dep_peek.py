"""Dry run of the new county planning sources: collect only, print counts; nothing loaded, no AI."""
import subprocess, sys
subprocess.run([sys.executable, "-u", "collectors/civicplus.py", "lancaster-county", "cumberland-county", "luzerne-county", "centre-county", "butler-county"])
subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "cumberland-county-reviews"])
