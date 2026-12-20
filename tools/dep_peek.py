"""Probe: look at pages of towns finding 0 documents."""
import re, requests
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin, urlparse
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
URLS = ["https://www.cityofarnoldpa.org/agenda-and-meeting-minutes", "https://www.cityofarnoldpa.org/",
        "https://bennertownship.org/planning-zoning/planning-commission/", "https://bennertownship.org/",
        "https://www.dicksoncityborough.org/en-US", "https://www.dicksoncityborough.org/",
        "https://northheidelbergtwp.org/board-of-supervisors-meetings/", "https://northheidelbergtwp.org/planning-commission/", "https://northheidelbergtwp.org/",
        "https://centretownship.com/zoning-plan-submissions-building-permits/"]
rp = {}
for u in URLS:
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    if h not in rp:
        r = RobotFileParser(); 
        try:
            t = requests.get(h + "/robots.txt", headers={"User-Agent": UA}, timeout=20)
            r.parse(t.text.splitlines() if t.status_code == 200 else [])
        except Exception as e: print("ROBOTS ERR", h, e); r.parse([])
        rp[h] = r
    if not rp[h].can_fetch(UA, u): print("ROBOTS BLOCK", u); continue
    try:
        r = requests.get(u, headers={"User-Agent": UA}, timeout=30)
    except Exception as e:
        print("GET", u, "ERR", e); continue
    print("GET", u, r.status_code, r.url, len(r.text))
    links = []
    for m in re.finditer(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', r.text, re.S | re.I):
        href, txt = m.group(1), re.sub(r'<[^>]+>|\s+', ' ', m.group(2)).strip()
        if re.search(r'minute|meeting|agenda|supervisor|council|planning|zoning|\.pdf|plan|subdivision|development', href + txt, re.I):
            links.append((txt[:50], urljoin(r.url, href)))
    seen = set()
    for l in links:
        if l[1] in seen: continue
        seen.add(l[1]); print("  ", l)
        if len(seen) > 45: break
