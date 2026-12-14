"""Probe: test East Earl / South Lebanon config; look at plan pages. Read-only."""
import re, sys, json, requests
sys.path.insert(0, "collectors")
from bs4 import BeautifulSoup
from urllib.parse import urljoin
def mask(s): return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", str(s))
import pagewatch
for k in ["east-earl-lancaster", "south-lebanon-lebanon"]:
    site = next(s for s in pagewatch.SITES if s[0] == k)
    print("SAVED", k, pagewatch.collect(site))
    for v in sorted(json.load(open(f"data/{k}/documents.json")).values(), key=lambda v: v["meeting_date"])[-6:]:
        print("   ", v["meeting_date"], v["board"], v["kind"], v["title"][:50], v.get("pages"), v.get("chars"))
H = {"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"}
KW = re.compile(r"\.pdf|download|wpdmdl|plan|DocumentCenter|uploads|files", re.I)
for u in ["https://northcoventrytownship.com/download/bos-2026-11-09/",
          "https://northamptontownship.com/information/subdivisions-land-developments",
          "https://franconiatownship.org/details/land-development", "https://www.plumstead.org/plan-development.html",
          "https://www.uppergwynedd.org/node/18721", "https://www.lowerprovidence.org/node/394"]:
    try:
        r = requests.get(u, headers=H, timeout=40); s = BeautifulSoup(r.text, "html.parser")
        print("PAGE", u, r.status_code, len(r.text), r.headers.get("content-type"))
        seen = set()
        for a in s.find_all("a", href=True):
            h = urljoin(r.url, a["href"]); t = a.get_text(" ", strip=True)[:70]
            if h in seen or not KW.search(h): continue
            seen.add(h); print("   ", mask(t), "|", h[:170])
            if len(seen) > 40: break
    except Exception as e: print("FAIL", u, str(e)[:150])
