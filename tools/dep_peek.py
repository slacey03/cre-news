"""Probe (read-only): na studios sites - which dated PDF archives (folders) exist beyond /minutes/."""
import os, re, sys, collections, requests
from urllib.parse import urljoin, urlparse
from urllib import robotparser
from bs4 import BeautifulSoup
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from nastudios import SITES
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
s = requests.Session(); s.headers["User-Agent"] = UA
DATED = re.compile(r"/(\d{1,2}[a-z]{3}\d{2}|[a-z]{3}\d{1,2}\d{2}|\d{6,8})[a-z_-]*\.pdf$", re.I)
for key, name, county, home in SITES:
    host = urlparse(home).netloc
    try:
        r = s.get(home, timeout=20)
    except Exception as e:
        print("T", key, "ERR", type(e).__name__); continue
    soup = BeautifulSoup(r.text, "html.parser")
    pages = {r.url}
    for a in soup.find_all("a", href=True):
        u = urljoin(r.url, a["href"]).split("#")[0]
        if urlparse(u).netloc == host and not u.lower().endswith(".pdf") and re.search(r"plan|zon|minute|agenda|meeting|board|commission|archive", u + a.get_text(), re.I):
            pages.add(u)
    dirs = collections.Counter(); samples = {}; pagesof = collections.defaultdict(set)
    for p in list(pages)[:15]:
        try:
            h = r.text if p == r.url else s.get(p, timeout=20).text
        except Exception:
            continue
        for a in BeautifulSoup(h, "html.parser").find_all("a", href=True):
            u = urljoin(p, a["href"])
            if u.lower().endswith(".pdf") and urlparse(u).netloc == host:
                d = urlparse(u).path.rsplit("/", 1)[0] or "/"
                if DATED.search(u):
                    dirs[d] += 1; samples.setdefault(d, u.rsplit("/", 1)[1]); pagesof[d].add(urlparse(p).path)
    print("T", key, "|", {d: (n, samples[d], sorted(pagesof[d])[:2]) for d, n in dirs.most_common(6)})
