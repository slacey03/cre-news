"""Probe: county plan sources (Lancaster, Adams)."""
import re, requests
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from bs4 import BeautifulSoup
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
def ls(u, pat=r"subdivision|land.?dev|review|plan|sld|agenda|packet"):
    try:
        rp = RobotFileParser(); p = urlparse(u); rp.set_url(f"{p.scheme}://{p.netloc}/robots.txt"); rp.read()
        r = requests.get(u, headers=H, timeout=30); print("LIST", u, r.status_code, r.url, "robots ok" if rp.can_fetch("ZoningTrackBot", u) else "ROBOTS NO")
        s = BeautifulSoup(r.text, "html.parser"); seen = set()
        for a in s.find_all("a", href=True):
            h = urljoin(r.url, a["href"]).split("#")[0]; t = " ".join(a.get_text(" ", strip=True).split())
            if h in seen or not t or not re.search(pat, t + " " + h, re.I): continue
            seen.add(h); print("   ", t[:70], "|", h[:140])
    except Exception as e: print("ERR", u, e)
for u in ["https://lancastercountyplanning.org/101/Plan-Review", "https://www.adamscountypa.gov/departments/officeofplanninganddevelopment",
          "https://www.adamscountypa.gov/departments/officeofplanninganddevelopment/panningcommission"]:
    ls(u, r"subdivision|land.?dev|review|sld|agenda|packet|\.pdf|DocumentCenter|/files?/")
