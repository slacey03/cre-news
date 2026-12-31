"""Probe: Lower Allen, Silver Spring, Mt Lebanon, Tredyffrin plan pages."""
import re, sys, requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
sys.path.insert(0, "collectors")
import pagewatch as pw
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
def show(u, opts, n=70):
    r = requests.get(u, headers=H, timeout=30)
    docs = pw.find_docs(r.text, u, "Planning Commission", opts)
    print("PAGE", u, r.status_code, "docs", len(docs))
    for d in sorted(docs, key=lambda d: d["meeting_date"], reverse=True)[:n]: print("  D", d["meeting_date"], d["title"][:120], "|", d["url"][-50:])
show("https://www.latwp.org/departments/community_development/subdivision_land_development_plans.php", {"undated": True, "keep": True, "row": True, "row_chars": 200})
show("https://www.sstwp.org/departments/community_development/current_plans.php", {"undated": True, "keep": True, "row": True, "row_chars": 200})
for u in ["https://mtlebanon.org/departments/planning/development/", "https://www.tredyffrin.gov/Projects"]:
    r = requests.get(u, headers=H, timeout=30); s = BeautifulSoup(r.text, "html.parser"); seen = set()
    print("LIST", u, r.status_code)
    main = s.find("main") or s
    for a in main.find_all("a", href=True):
        h = urljoin(r.url, a["href"]).split("#")[0]; t = " ".join(a.get_text(" ", strip=True).split())
        if h in seen or not t: continue
        seen.add(h)
        if urlparse(h).path.startswith(urlparse(r.url).path.rstrip("/") + "/") or re.search(r"\.pdf", h, re.I): print("  A", t[:70], "|", h[-100:])
