"""Probe: Altoona fix test; North Franklin / Upper Uwchlan pages."""
import sys, os, json, re, requests
sys.path.insert(0, "collectors")
os.environ.setdefault("LOOKBACK_DAYS", "190")
import pagewatch
from bs4 import BeautifulSoup
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0)"
site = next(x for x in pagewatch.SITES if x[0] == "altoona-blair")
print("SAVED altoona", pagewatch.collect(site))
j = json.load(open("data/altoona-blair/documents.json"))
for d in (j.values() if isinstance(j, dict) else j):
    print("DOC", d.get("meeting_date"), d.get("kind"), d.get("board"), d.get("title"))
def get(url):
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=30); print("GET", url, r.status_code, r.url, len(r.text)); return r.text
    except Exception as e:
        print("GET", url, "ERR", str(e)[:150]); return ""
print("DRIVE", get("https://drive.google.com/robots.txt")[:300])
for u in ["https://northfranklin.org/wp-sitemap.xml", "https://northfranklin.org/sitemap_index.xml", "https://northfranklin.org/page-sitemap.xml"]:
    t = get(u)
    for m in re.findall(r"<loc>([^<]+)</loc>", t): print("  LOC", m)
t = get("https://www.upperuwchlan-pa.gov/Archive.aspx?AMID=56")
s = BeautifulSoup(t, "html.parser")
for sel in s.find_all("select"): print("  SEL", sel.get("id"), len(sel.find_all("option")))
n = 0
for a in s.find_all("a", href=True):
    if re.search(r"Archive|ViewFile|ADID", a["href"]):
        n += 1
        if n < 60: print("  A", a.get_text(" ", strip=True)[:80], "|", a["href"][:120])
print("ARCH links", n)
