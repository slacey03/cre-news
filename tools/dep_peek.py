"""Probe: candidate plan pages, part 2 (read only)."""
import re, sys
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
PAGES = ["https://uatwp.org/departments/community_development/development_projects.php",
         "https://www.calntownship.org/upcomingdevelopments.html",
         "https://www.cranberrytownship.org/595/Land-Development",
         "https://www.cranberrytownship.org/2233/Development-Data-Info"]
for page in PAGES:
    try:
        host = "/".join(page.split("/")[:3]); s = PoliteSession(host); r = s.get(page)
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:80], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        links = [l for l in links if l[1].split("#")[0] != page]
        print("PG", page, r.status_code, len(links), "links")
        rx = r"\.pdf|DocumentCenter/View|/uploads/|/files/|plan|subdivision|sketch|project"
        for t, u in [l for l in links if re.search(rx, l[0] + l[1], re.I)][:60]: print("   ", repr(t), u[:170])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:150])
# Plumstead: SharePoint share links — robots + does ?download=1 give a PDF?
s = PoliteSession("https://www.plumstead.org"); r = s.get("https://www.plumstead.org/plan-development.html")
soup = BeautifulSoup(r.text, "html.parser")
sp = [a["href"] for a in soup.find_all("a", href=True) if "sharepoint.com" in a["href"]]
print("plumstead sharepoint links", len(sp))
import requests
print("robots:", requests.get("https://plumsteadgov-my.sharepoint.com/robots.txt", timeout=20).text[:400])
for u in sp[:3]:
    d = u + ("&" if "?" in u else "?") + "download=1"
    try:
        x = requests.get(d, timeout=60, headers={"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"})
        print("DL", x.status_code, x.headers.get("content-type"), len(x.content), x.url[:120], x.content[:8])
    except Exception as e: print("DL ERR", e)
