"""Probe: find each PA county planning commission's agenda/minutes pages (robots.txt respected). Read-only; writes nothing."""
import re, sys, json, time, collections, urllib.robotparser, requests
from urllib.parse import urljoin, urlparse
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
H = {"User-Agent": UA}
W = "https://en.wikipedia.org/wiki/"
soup = BeautifulSoup(requests.get(W + "List_of_counties_in_Pennsylvania", headers=H, timeout=30).text, "html.parser")
counties = []
for a in soup.select("table.wikitable tbody tr th a, table.wikitable tbody tr td a"):
    t = a.get_text(strip=True)
    if t.endswith(" County") and a.get("href", "").startswith("/wiki/") and t not in [c[0] for c in counties]:
        counties.append((t, a["href"]))
print("T counties:", len(counties))
def site(href):
    s = BeautifulSoup(requests.get("https://en.wikipedia.org" + href, headers=H, timeout=30).text, "html.parser")
    for tr in s.select("table.infobox tr"):
        if tr.th and "Website" in tr.th.get_text():
            a = tr.select_one("a[href^=http]")
            return a["href"] if a else None
robots = {}
def ok(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    if h not in robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(h + "/robots.txt", headers=H, timeout=20); rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception: rp.parse([])
        robots[h] = rp
    return robots[h].can_fetch(UA, u)
def get(u):
    if not ok(u): return None
    try:
        r = requests.get(u, headers=H, timeout=25)
        return r.text if r.status_code == 200 and "html" in r.headers.get("content-type", "") else None
    except Exception: return None
DOC = re.compile(r"\.pdf|ViewFile|showpublisheddocument|getmedia|DocumentCenter/View|/Document[_ ]Center/", re.I)
PLAN = re.compile(r"planning", re.I)
def scan(c):
    name, href = c
    try: home = site(href)
    except Exception: home = None
    if not home: return name, None, []
    seen, found, queue = set(), [], [(home, 0)]
    while queue and len(seen) < 25:
        u, d = queue.pop(0)
        if u in seen: continue
        seen.add(u); html = get(u)
        if not html: continue
        for a in BeautifulSoup(html, "html.parser").find_all("a", href=True):
            full = urljoin(u, a["href"]).split("#")[0]; txt = a.get_text(" ", strip=True)
            blob = full + " " + txt
            if DOC.search(full) and re.search(r"agenda|minutes|meeting", blob, re.I) and (PLAN.search(blob) or PLAN.search(u)):
                found.append((u, txt[:60], full[:160]))
            elif d < 2 and urlparse(full).netloc.endswith(urlparse(home).netloc.removeprefix("www.")) and (PLAN.search(blob) or (d == 1 and re.search(r"agenda|minutes|meeting", blob, re.I))):
                queue.append((full, d + 1))
        time.sleep(0.5)
    return name, home, found
res = list(ThreadPoolExecutor(8).map(scan, counties))
good = 0
for name, home, found in sorted(res):
    yrs = collections.Counter(re.findall(r"20(2[4-6])", " ".join(f[1] + f[2] for f in found)))
    pages = collections.Counter(f[0] for f in found)
    if found: good += 1
    print(f"T {name:22s} docs {len(found):3d} | 2026:{yrs.get('26',0)} 2025:{yrs.get('25',0)} | page {pages.most_common(1)[0][0][:110] if pages else '-'} | site {home}")
print("T counties with planning docs found:", good)
