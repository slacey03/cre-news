"""Probe: dry-run the OCR pass query + a short real OCR pass (5 min), then count matches (no assign)."""
import os, sys, time
sys.path.insert(0, os.path.dirname(__file__))
import subprocess
subprocess.run("sudo apt-get install -y -qq tesseract-ocr >/dev/null 2>&1", shell=True)
os.environ["PLAN_MINUTES"] = "6"
import plan_sheets as ps
from db import connect, run_ddl
c = connect()
run_ddl(c, ps.SETUP)
t = time.time(); rows = c.execute(ps.OCR_SQL).fetchall()
print("OCRQ packets", len(rows), "sheets", sum(len(r[1]) for r in rows), "secs", round(time.time() - t, 1), "unlinked-packets", sum(1 for r in rows if not r[3]))
ps.ocr_pass(c)
print("OCRDONE", c.execute("select count(*) from plan_sheets where ocr").fetchone())
