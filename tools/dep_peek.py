"""Probe: list document links on Chester, Delaware and York county planning pages (read only)."""
import re, sys
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
PAGES = ["https://www.chescoplanning.org/PlanReview/Reports.cfm",
         "https://delcopa.gov/planning/dev/agendas",
         "https://www.ycpc.org/", "https://www.ycpc.org/sitemap.xml", "https://www.ycpc.org/DocumentCenter"]
for page in PAGES:
    try:
        host = "/".join(page.split("/")[:3]); s = PoliteSession(host); r = s.get(page)
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:70], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        locs = [l.get_text() for l in soup.find_all("loc")]
        print("PG", page, r.status_code, len(links), "links", len(locs), "locs")
        rx = r"\.pdf|DocumentCenter/View|staff|report|agenda|review|plan" 
        for t, u in [l for l in links if re.search(rx, l[0] + l[1], re.I)][:40]: print("   ", repr(t), u[:160])
        for u in [l for l in locs if re.search(r"staff|report|review|agenda|plan", l, re.I)][:40]: print("   LOC", u)
    except Exception as e:
        print("PG", page, "ERR", str(e)[:150])
