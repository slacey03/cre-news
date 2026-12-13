"""Probe: Middletown Township (Bucks) pages through pagewatch.find_docs (robots: none). Read-only."""
import re, sys, requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
sys.path.insert(0, "collectors")
from civicplus import UA
import pagewatch as pw

H = "https://www.middletownbucks.org"
print("robots:", requests.get(H + "/robots.txt", headers={"User-Agent": UA}, timeout=30).status_code)
pages = [H + "/Government/Board-of-Supervisors/Agendas-Minutes", H + "/Community/Township-Info/Land-Developments",
         H + "/Departments/Building-Zoning/Planning-Commission.aspx", H + "/BZ", H + "/Departments/Building-Zoning"]
seen = set()
for u in pages:
    r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    print(f"\n### {r.status_code} {u} -> {r.url} len={len(r.text)}")
    soup = BeautifulSoup(r.text, "html.parser")
    links = list(dict.fromkeys((" ".join(a.get_text(" ").split())[:70], urljoin(r.url, a["href"].strip()).split("#")[0]) for a in soup.find_all("a", href=True)))
    for t, h in links:
        if re.search(r"getattachment|\.pdf|agenda|minute|planning|zoning|hearing|land-dev|subdivision", h + " " + t, re.I) and h not in seen:
            seen.add(h); print("   L", t, "|", h[:170])
    for opts in [{"doc": r"getattachment|\.pdf"}]:
        docs = pw.find_docs(r.text, r.url, None, dict(opts, default="Planning Commission"), fallback_date=None)
        print("  find_docs dated:", len(docs))
        for d in docs[:25]: print("   F", d["meeting_date"], d["board"], d["kind"], d["title"][:60], "|", d["url"][-80:])
