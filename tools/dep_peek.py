"""Probe (read-only): find agenda pages for Lehigh Valley towns and test them with pagewatch.find_docs."""
import os, re, sys, collections, requests
from datetime import date, timedelta
from urllib.parse import urljoin, urlparse
from urllib import robotparser
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from pagewatch import find_docs
from bs4 import BeautifulSoup
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
TOWNS = {"fountain-hill": "https://www.fountainhill.org", "heidelberg": "https://www.heidelberglehigh.org", "lower-milford": "https://www.lowermilford.org",
 "lynn": "https://www.lynntwp.org", "salisbury": "https://www.salisburylehighpa.gov", "bangor": "https://bangorborough.org", "bath": "https://bathborough.org",
 "east-bangor": "https://eastbangorborough.org", "glendon": "https://glendonboro.com", "hellertown": "https://hellertownborough.org",
 "north-catasauqua": "https://www.northcatasauqua.org", "pen-argyl": "https://penargylborough.com", "portland": "https://portlandboroughpa.com",
 "stockertown": "https://stockertown.org", "tatamy": "https://www.tatamypa.com", "walnutport": "https://walnutportpa.org", "west-easton": "https://westeaston.gov",
 "wind-gap": "https://windgap-pa.gov", "williams": "https://www.williamstwp.org", "bethlehem-twp": "https://www.bethlehemtownship.org",
 "northampton-boro": "https://northamptonborough.org", "roseto": "https://www.rosetoborough.org", "palmer": "https://www.palmertwp.com",
 "upper-mount-bethel": "https://www.umbt.org", "chapman": "https://www.chapmanborough.com"}
KEEP = re.compile(r"agenda|minute|meeting|planning|zoning|board|commission|council|supervisor|hearing|government|document", re.I)
SKIPX = re.compile(r"\.(pdf|docx?|jpg|png|gif|svg|ico|css|js|xml)(\?|$)|mailto:|tel:|facebook|twitter|youtube|instagram|wp-json|xmlrpc|/feed|calendar/\d|/event/", re.I)
since = (date.today() - timedelta(days=365)).isoformat()
s = requests.Session(); s.headers["User-Agent"] = UA
for key, home in TOWNS.items():
    host = urlparse(home).netloc.replace("www.", "")
    rp = robotparser.RobotFileParser()
    try:
        rb = s.get(urljoin(home, "/robots.txt"), timeout=15); rp.parse(rb.text.splitlines() if rb.ok else [])
    except Exception: rp.parse([])
    seen, queue, results = set(), [(home, 0)], []
    while queue and len(seen) < 45:
        url, depth = queue.pop(0)
        if url in seen: continue
        seen.add(url)
        if not rp.can_fetch(UA, url): results.append((url, "robots-blocked", 0, {})); continue
        try:
            r = s.get(url, timeout=20)
        except Exception as e:
            continue
        if r.status_code != 200 or "html" not in r.headers.get("content-type", ""): continue
        docs = [d for d in find_docs(r.text, r.url, None) if d["meeting_date"] >= since]
        if docs:
            results.append((r.url, "ok", len(docs), collections.Counter(f"{d['board']}/{d['kind']}" for d in docs)))
        if depth < 2:
            for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
                u = urljoin(r.url, a["href"]).split("#")[0]
                if urlparse(u).netloc.replace("www.", "") != host or SKIPX.search(u) or u in seen: continue
                if KEEP.search(u + " " + a.get_text(" ", strip=True)): queue.append((u, depth + 1))
    results.sort(key=lambda x: -x[2])
    print("T ==", key, f"pages checked {len(seen)}")
    for u, st, n, c in results[:7]:
        print("T   ", n, st, u, dict(c))
