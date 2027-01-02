"""Probe: test Munibit connector (East Coventry) + North Heidelberg follow."""
import sys, requests
sys.path.insert(0, "collectors")
import pagewatch as pw
from civicplus import PoliteSession
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
s1, s2 = PoliteSession("https://eastcoventry-pa.gov"), PoliteSession("https://app.membershipware.com")
get = lambda u: (s2 if "membershipware" in u else s1).get(u)
u = "https://eastcoventry-pa.gov/agendasandminutes"
docs = pw.munibit_docs(get(u).text, u, get, r"supervisors|planning|zoning", {"Governing Body": "2026-12-15"})
docs = [d for d in docs if d["meeting_date"] >= "2026-06-01"]
print("N", len(docs))
for d in sorted(docs, key=lambda d: d["meeting_date"]): print("D", d["meeting_date"], d["board"], d["kind"], d["title"][:50])
x = s1.get(sorted(docs, key=lambda d: d["meeting_date"])[-1]["url"])
print("PDF", x.status_code, x.headers.get("content-type"), x.content[:8], len(x.content))
t, n = pw.pdf_text(x.content); print("TEXT", n, t[:300].replace("\n", " "))
