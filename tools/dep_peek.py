"""Probe: Manheim Township development projects page via the page watcher. Read-only."""
import re, sys, json, requests
sys.path.insert(0, "collectors")
from bs4 import BeautifulSoup
from urllib.parse import urljoin
def mask(s): return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", str(s))
H = {"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"}
u = "https://www.manheimtownship.org/1547/Proposed-Development-Projects-Under-Revi"
r = requests.get(u, headers=H, timeout=40); s = BeautifulSoup(r.text, "html.parser")
print("PAGE", r.status_code, len(r.text))
for a in s.find_all("a", href=True):
    h = urljoin(u, a["href"])
    if "DocumentCenter" in h: print("   ", mask(a.get_text(" ", strip=True)[:80]), "|", h[:150])
import pagewatch
site = next(x for x in pagewatch.SITES if x[0] == "manheim-lancaster")
print("SAVED", pagewatch.collect(site))
for v in json.load(open("data/manheim-lancaster/documents.json")).values():
    print("   ", v["meeting_date"], v["kind"], v["title"][:60], v.get("pages"), v.get("chars"))
