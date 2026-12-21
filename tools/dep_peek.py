"""Probe: test portal towns (45 days)."""
import sys, os, subprocess, json, glob
sys.path.insert(0, os.path.dirname(__file__))
subprocess.run("sudo apt-get install -y -qq tesseract-ocr poppler-utils >/dev/null 2>&1; pip -q install pdf2image pytesseract",shell=True)
r=subprocess.run("LOOKBACK_DAYS=45 timeout 1200 python collectors/civicclerk.py upper-darby-delaware moon-allegheny ferguson-centre north-strabane-washington pine-allegheny richland-allegheny easttown-chester",shell=True,capture_output=True,text=True); print(r.stdout[-9000:]); print(r.stderr[-500:])
import re
from db import connect
c=connect()
print("COSTPERDOC", c.execute("select round(sum(cost)::numeric,2), sum(jsonb_array_length(doc_ids)) from extract_batches where jsonb_typeof(doc_ids)='array' and coalesce(finished_at,submitted_at) > now()-interval '20 days'").fetchone())
