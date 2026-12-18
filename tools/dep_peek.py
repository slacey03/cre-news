"""Probe: test-collect Upper Allen Township with its Development Projects page (runner-only data)."""
import sys, json
sys.path.insert(0, "collectors")
import pagewatch
site = [x for x in pagewatch.SITES if x[0] == "upper-allen-cumberland"][0]
page = site[3][-1]
s = pagewatch.PoliteSession("https://uatwp.org") if hasattr(pagewatch, "PoliteSession") else None
import requests
from civicplus import PoliteSession
r = PoliteSession("https://uatwp.org").get(page[0])
docs = pagewatch.find_docs(r.text, page[0], page[1], page[2], fallback_date=__import__("datetime").date.today())
print("found on page:", len(docs))
for d in sorted(docs, key=lambda d: d["meeting_date"], reverse=True): print("  ", d["meeting_date"], d["kind"], d["title"][:60], d["url"][:120])
