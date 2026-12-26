"""Probe: Upper Uwchlan Archive Center; North Franklin pages."""
import sys, re
sys.path.insert(0, "collectors")
import pagewatch
from civicplus import PoliteSession
from bs4 import BeautifulSoup
u = "https://www.upperuwchlan-pa.gov/Archive.aspx"
s = PoliteSession(u); h = s.get(u).text
soup = BeautifulSoup(h, "html.parser")
for sel in soup.find_all("select", id=re.compile(r"^amid", re.I)):
    head = sel.find_previous("label"); opts = sel.find_all("option")
    print("SEL", head.get_text(" ", strip=True) if head else "-", len(opts), [o.get_text(" ", strip=True)[:40] for o in opts[:3]])
for a in soup.find_all("a", href=re.compile(r"AMID=\d+", re.I)): print("AMID", a.get_text(" ", strip=True)[:60], a["href"])
docs = pagewatch.archive_docs(h, u)
print("ARCHIVE_DOCS", len(docs))
for d in sorted(docs, key=lambda d: d["meeting_date"])[-12:]: print("  D", d["meeting_date"], d["board"], d["kind"], d["title"][:60])
for u in ["https://northfranklin.org/sitemap.xml", "https://northfranklin.org/wp-sitemap.xml", "https://northfranklin.org/sitemap_index.xml"]:
    try:
        t = PoliteSession(u).get(u).text
        locs = re.findall(r"<loc>([^<]+)</loc>", t)
        print("SM", u, len(locs)); [print("  L", l) for l in locs if re.search(r"minut|meet|agend|sitemap", l, re.I)][:40]
    except Exception as e: print("SM", u, "ERR", str(e)[:120])
