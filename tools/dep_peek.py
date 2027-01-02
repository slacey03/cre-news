"""Probe: East Coventry redesign + North Heidelberg pages."""
import sys, re, requests
sys.path.insert(0, "collectors")
import pagewatch as pw
from bs4 import BeautifulSoup
from urllib.parse import urljoin
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
for u, b in [("https://eastcoventry-pa.gov/agendasandminutes", "Board of Supervisors"),
             ("https://eastcoventry-pa.gov/planningcommission", "Planning Commission"),
             ("https://eastcoventry-pa.gov/zoninghearingboard", "Zoning Hearing Board"),
             ("https://eastcoventry-pa.gov/planning-zoning", "Planning Commission"),
             ("https://northheidelbergtwp.org/board-of-supervisors-meetings/", "Board of Supervisors"),
             ("https://northheidelbergtwp.org/reorganization-agenda/", "Board of Supervisors")]:
    r = requests.get(u, headers=H, timeout=30)
    t = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.I | re.S)
    print("GET", u, r.status_code, len(r.text), t.group(1).strip()[:60] if t else "-", r.text.lower().count(".pdf"))
    docs = pw.find_docs(r.text, u, b, {})
    for d in sorted(docs, key=lambda d: d["meeting_date"])[-12:]:
        print("   D", d["meeting_date"], d["board"], d["kind"], d["title"][:50], d["url"][-60:])
    if len(docs) < 3:
        s = BeautifulSoup(r.text, "html.parser")
        for a in s.find_all("a", href=True):
            h = urljoin(u, a["href"])
            if re.search(r"\.pdf|docs\.google|drive|document|download|agenda|minute|meeting", h, re.I):
                print("   A", a.get_text(" ", strip=True)[:50], "|", h[:150])
