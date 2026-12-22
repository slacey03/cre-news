"""Probe: run CivicClerk for 3 new towns; list links on two plan pages."""
import sys, os, re, subprocess, json, requests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
def links(u):
    r = requests.get(u, timeout=30, headers={"User-Agent": UA}); s = BeautifulSoup(r.text, "html.parser")
    print("PAGE", u, r.status_code)
    out = []
    for a in s.find_all("a", href=True):
        t = " ".join(a.get_text(" ", strip=True).split())[:80]; h = urljoin(u, a["href"])
        out.append((t, h))
    return out
for u in ["https://www.upperprovmcpa.gov/474/Planning-and-Land-Development-Projects", "https://www.montgomerytwp.org/departments/planning-zoning-code-enforcement/land-development/"]:
    try:
        L = links(u)
        for t, h in L:
            if re.search(r"DocumentCenter|\.pdf|/media/|land-development/[a-z0-9-]+/?$|/\d{3,4}/", h, re.I): print("  L", (t, h))
    except Exception as e: print("ERR", u, e)
try:
    for t, h in links("https://www.montgomerytwp.org/departments/planning-zoning-code-enforcement/land-development/penn-medicine-project/"):
        if re.search(r"\.pdf|/media/", h, re.I): print("  M", (t, h))
except Exception as e: print("ERR", e)
r = subprocess.run("LOOKBACK_DAYS=730 timeout 2400 python -u collectors/civicclerk.py abington-montgomery norristown-montgomery upper-providence-montgomery", shell=True, capture_output=True, text=True)
print("RUN"); print(r.stdout[-5000:]); print(r.stderr[-1500:])
for k in ["abington-montgomery", "norristown-montgomery", "upper-providence-montgomery"]:
    p = f"data/{k}/documents.json"
    if os.path.exists(p):
        d = json.load(open(p)); print("DOCS", k, len(d))
        from collections import Counter
        print("  boards", Counter(v.get("board") for v in d.values()).most_common(8))
        print("  dates", sorted(v.get("meeting_date") or "" for v in d.values())[:1], sorted(v.get("meeting_date") or "" for v in d.values())[-1:])
