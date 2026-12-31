"""Probe: Tredyffrin / Upper Salford / Mt Lebanon project pages."""
import re, requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
def ls(u, depth=1):
    r = requests.get(u, headers=H, timeout=30); s = BeautifulSoup(r.text, "html.parser"); seen = set(); subs = []
    print("LIST", u, r.status_code)
    for a in s.find_all("a", href=True):
        h = urljoin(r.url, a["href"]).split("#")[0]; t = " ".join(a.get_text(" ", strip=True).split())
        if h in seen or not t: continue
        seen.add(h)
        if re.search(r"\.pdf|DocumentCenter|/Files/|download", h, re.I): print("  F", t[:70], "|", h[-90:])
        elif urlparse(h).path.lower().startswith(urlparse(r.url).path.lower().rstrip("/") + "/"): print("  S", t[:70], "|", h[-90:]); subs.append(h)
    return subs
for sub in ls("https://www.tredyffrin.gov/Projects/Planning-Zoning")[:6]: ls(sub)
ls("https://uppersalfordtownship.com/building-and-zoning/")
ls("https://mtlebanon.org/departments/planning/development/")
