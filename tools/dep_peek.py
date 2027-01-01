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
r = requests.get("https://www.adamscountypa.gov/departments/officeofplanninganddevelopment/panningcommission", headers=H, timeout=30)
soup = BeautifulSoup(r.text, "html.parser")
a = soup.find("a", href=re.compile("ACPC_Packet_Jan"))
par = a
for _ in range(4): par = par.parent
print(str(par)[:3000])
ls("https://lancastercountyplanning.org/140/Subdivision-Land-Development-Reviews", r"review|\.pdf|DocumentCenter|subdivision|land")
