"""Probe: Adams County line dates (listing only)."""
import sys, re, requests
sys.path.insert(0, "collectors")
import pagewatch as pw
from bs4 import BeautifulSoup
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
u = "https://www.adamscountypa.gov/departments/officeofplanninganddevelopment/panningcommission"
r = requests.get(u, headers=H, timeout=30)
for d in sorted(pw.find_docs(r.text, u, "County Planning Commission", {"line_date": True}), key=lambda d: d["meeting_date"]):
    print(d["meeting_date"], d["kind"], d["title"][:40], d["url"][-45:])
s = BeautifulSoup(r.text, "html.parser")
for h in s.find_all(["h2", "h3", "h4", "h5"]): print("H", h.name, h.get_text(" ", strip=True)[:60])
