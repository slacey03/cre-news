"""Probe: county planning sites -> plan review / agenda pages."""
import re, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
from urllib import robotparser
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
PAT = r"subdivision|land.?dev|review|agenda|packet|planning.commission|act.?247|current.?(plans|projects)|development"
for u in ["https://lancastercountyplanning.org/", "https://www.ycpc.org/", "https://www.chescoplanning.org/", "https://www.montgomerycountypa.gov/753/Planning-Commission",
          "https://www.lancastercountyplanning.org/189/Planning-Commission", "https://www.ycpc.org/190/Planning-Commission"]:
    try:
        rp = robotparser.RobotFileParser(urljoin(u, "/robots.txt")); rp.read()
        r = requests.get(u, headers=H, timeout=30)
        print("GET", u, r.status_code, len(r.text), "robots_ok", rp.can_fetch("ZoningTrackBot", u))
        s = BeautifulSoup(r.text, "html.parser"); seen = set()
        for a in s.find_all("a", href=True):
            h = urljoin(u, a["href"]); t = a.get_text(" ", strip=True)
            if h in seen or urlparse(h).netloc != urlparse(u).netloc: continue
            if re.search(PAT, t + " " + h, re.I):
                seen.add(h); print("   A", t[:60], "|", h[:120])
    except Exception as e:
        print("ERR", u, str(e)[:150])
