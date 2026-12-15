"""Probe (read-only): Adams County PC + SLD submitted pages."""
import sys, re, requests, fitz
sys.path.insert(0, "collectors")
import pagewatch as P
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = requests.Session(); s.headers["User-Agent"] = UA
H = "https://www.adamscountypa.gov/departments/officeofplanninganddevelopment/"
for u in [H + "panningcommission", H + "sldplanssubmitted"]:
    r = None
    for _ in range(3):
        try: r = s.get(u, timeout=60); break
        except Exception as e: print("E", str(e)[:80])
    if r is None: continue
    soup = BeautifulSoup(r.text, "html.parser")
    main = soup.find("main") or soup
    print("PAGE", u, r.status_code)
    print("TEXT", " ".join(main.get_text(" ", strip=True).split())[:1500])
    for a in main.find_all("a", href=True):
        h = urljoin(u, a["href"]); t = " ".join(a.get_text(" ", strip=True).split())
        if "getmedia" in h or "http" in a["href"] and "adamscountypa" not in h: print("A", t[:70], "|", h[:160])
    docs = P.find_docs(r.text, u, "Planning Commission", {})
    for d in sorted(docs, key=lambda d: str(d['meeting_date']), reverse=True): print("D", d['meeting_date'], d['kind'], d['title'][:60], d['url'][-60:])
pk = [d for d in P.find_docs(s.get(H + "panningcommission", timeout=90).text, H, "PC", {}) if d['kind'] == 'packet' or 'acket' in d['title']]
for d in sorted(pk, key=lambda d: str(d['meeting_date']), reverse=True)[:2]:
    x = s.get(d['url'], timeout=90)
    if x.content[:4] == b"%PDF":
        doc = fitz.open(stream=x.content, filetype="pdf")
        big = [i for i, p in enumerate(doc) if max(p.rect.width, p.rect.height) > 1000]
        print("PK", d['meeting_date'], doc.page_count, "pages; large sheets:", big[:20], "|", doc[0].get_text()[:300].replace("\n", " "))
