"""Probe: Schuylkill plans entry (list only)."""
import sys
from datetime import date
sys.path.insert(0, "collectors")
import pagewatch
from civicplus import PoliteSession
site = next(s for s in pagewatch.SITES if s[0] == "schuylkill-chester-plans")
url, board, opts = site[3][0]
html = PoliteSession(url).get(url).text
for d in pagewatch.find_docs(html, url, board, opts, fallback_date=date.today()): print("D", d["meeting_date"], d["title"][:90], d["url"][-40:])
