"""Probe: test the Monroe (Cumberland) plan-page entry (lists only)."""
import sys
from datetime import date
sys.path.insert(0, "collectors")
import pagewatch
from civicplus import PoliteSession
site = next(s for s in pagewatch.SITES if s[0] == "monroe-cumberland-plans")
url, board, opts = site[3][0]
html = PoliteSession("https://monroetwp.net").get(url).text
for d in pagewatch.find_docs(html, url, board, opts, fallback_date=date.today()): print("D", d["meeting_date"], d["title"][:90], d["url"][-50:])
