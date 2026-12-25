"""Probe: test the Upper Allen plan-page entry (lists only, no downloads)."""
import sys
from datetime import date, timedelta
sys.path.insert(0, "collectors")
import pagewatch
from civicplus import PoliteSession
site = next(s for s in pagewatch.SITES if s[0] == "upper-allen-cumberland-plans")
url, board, opts = site[3][0]
html = PoliteSession("https://www.uatwp.org").get(url).text
docs = pagewatch.find_docs(html, url, board, opts, fallback_date=date.today())
cut = (date.today() - timedelta(days=pagewatch.PLAN_POST_DAYS)).isoformat()
print("FOUND", len(docs), "within 24 months", sum(d["meeting_date"] >= cut for d in docs))
for d in sorted(docs, key=lambda d: d["meeting_date"]): print("D", d["meeting_date"], d["kind"], d["title"][:70], d["url"][-60:])
