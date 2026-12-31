"""Probe: Mount Joy events."""
import re, sys, requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup
sys.path.insert(0, "collectors")
import pagewatch as pw
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
for u in ["https://www.mtjoytwp.org/events/list/?eventDisplay=past", "https://www.mtjoytwp.org/events/pc-27-1/",
          "https://www.mtjoytwp.org/events/board-of-supervisors-meeting-2/", "https://www.mtjoytwp.org/events/zhb27-1/",
          "https://www.mtjoytwp.org/our-township/board-commissions/"]:
    r = requests.get(u, headers=H, timeout=30); s = BeautifulSoup(r.text, "html.parser"); seen = set()
    print("PAGE", u, r.status_code, len(r.text))
    for a in s.find_all("a", href=True):
        h = urljoin(r.url, a["href"]).split("#")[0]; t = " ".join(a.get_text(" ", strip=True).split())
        if h in seen: continue
        seen.add(h)
        if re.search(r"/events/(?!list|category|month|today|\?)|\.pdf|agenda|minute", h, re.I): print("  A", t[:70], "|", h)
DV = "https://www.mtjoytwp.org/category/development/"
opts = {"undated": True, "keep": True,
        "match": r"^(?!.*(minutes|review|letter|study|deed|petition|amendment|approval|traffic|report|memorandum|delineation|certification|owners|trip|volume|roadway|sound|electrical|application|scheduling|notice|limit.trucks|zoning.data)).*(plan|rendering|drawing)"}
r = requests.get(DV, headers=H, timeout=30)
docs = pw.find_docs(r.text, DV, "Zoning Hearing Board", opts)
print("DEV", len(docs))
for d in docs: print("  D", d["meeting_date"], d["kind"], d["title"][:90], d["url"][-60:])
