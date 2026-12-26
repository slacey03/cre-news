"""Probe: dump anchors on minutes pages."""
import sys, re
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
urls = ["https://www.macungie.pa.us/", "https://www.macungie.pa.us/council_minutes.html", "https://plainfieldtownship.org/bos-minutes.html",
        "https://www.whitehalltownship.org/boc-minutes", "https://www.lehightonborough.org/council-minutes", "https://northfranklin.org/"]
for u in urls:
    try:
        r = PoliteSession(u).get(u)
        print("U", u, r.status_code, r.url, len(r.text))
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split())[:70]
            h = a["href"]
            if re.search(r"^(#|mailto|tel)", h): continue
            print("   A", t, "->", h[:120])
        for f in soup.find_all(["iframe", "embed", "object"]):
            print("   F", f.name, (f.get("src") or f.get("data") or "")[:150])
        print("   TXT", re.sub(r"\s+", " ", soup.get_text(" "))[:600])
    except Exception as e:
        print("U", u, "ERR", str(e)[:200])
