"""Probe (read-only): where does Maxatawny link its planning-commission files?"""
import re, requests
from urllib.parse import urljoin
from bs4 import BeautifulSoup
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
s = requests.Session(); s.headers["User-Agent"] = UA
H = "https://www.maxatawny.org/"
print("T robots", s.get(H + "robots.txt", timeout=20).text[:300].replace("\n", " | "))
home = s.get(H, timeout=20)
links = [(a.get_text(" ", strip=True)[:40], urljoin(H, a["href"])) for a in BeautifulSoup(home.text, "html.parser").find_all("a", href=True)]
print("T home links", len(links)); print("T", [l for l in links if not l[1].lower().endswith('.pdf')][:60])
print("T home pdfs", [l for l in links if l[1].lower().endswith('.pdf')][:20])
for p in ["planning.html", "pc-minutes.html", "planning-commission.html", "planning_minutes.html", "pc_minutes.html", "planning/", "zoning.html", "zhb.html", "agendas.html", "meetings.html"]:
    try:
        r = s.get(H + p, timeout=15)
        pdfs = re.findall(r'href="([^"]+\.pdf)"', r.text, re.I)
        print("T try", p, r.status_code, len(pdfs), pdfs[:6])
    except Exception as e:
        print("T try", p, "ERR", type(e).__name__)
r = s.get(H + "planning/20feb25.pdf", timeout=20); print("T file", r.status_code, r.headers.get("content-type"), len(r.content))
