import sys, io, re, time, urllib.robotparser
from urllib.parse import urljoin, urlparse
import requests, pymupdf
from bs4 import BeautifulSoup
UA = "ZoningTrack (zoningtrack.com)"
_r = {}
def allowed(u):
    h = urlparse(u); b = f"{h.scheme}://{h.netloc}"
    if b not in _r:
        rp = urllib.robotparser.RobotFileParser()
        try: t = requests.get(b + "/robots.txt", timeout=20, headers={"User-Agent": UA}); rp.parse(t.text.splitlines() if t.ok else [])
        except Exception: rp.parse([])
        _r[b] = rp
    return _r[b].can_fetch(UA, u)
def pdfcheck(u):
    if not allowed(u): return "robots"
    try:
        r = requests.get(u, timeout=120, headers={"User-Agent": UA})
        if r.content[:4] != b"%PDF": return f"not pdf ({r.status_code} {r.headers.get('content-type','')[:25]})"
        d = pymupdf.open(stream=r.content, filetype="pdf")
        big = sum(1 for p in d if max(p.rect.width, p.rect.height) >= 1200)
        imgs = sum(1 for p in d if p.get_images() and len(p.get_text().split()) < 60)
        return f"{len(r.content)/1e6:.1f}MB pages={len(d)} oversized={big} image-pages={imgs}"
    except Exception as e: return "err " + str(e)[:60]
SRC = {
 "cumberland": ("https://www.cumberlandcountypa.gov/4891/SubdivisionLand-Development-Comments-Pla", r"DocumentCenter/View"),
 "lvpc_portal": ("https://lvpc.org/planlv-portal", r"\.pdf|portal|review|arcgis|hub"),
 "lvpc_meetings": ("https://lvpc.org/lvpc-meetings", r"\.pdf|img1\.wsimg|downloads"),
 "lancaster": ("https://lancastercountyplanning.org/AgendaCenter", r"ViewFile/Agenda"),
 "adams": ("https://www.adamscountypa.gov/getmedia/68de1f51-d8e0-4898-b742-f4e59a8fdb6d/ACPC_Packet_Jan.pdf", None),
 "delaware": ("https://delcopa.gov/development-review", r"\.pdf|review"),
 "chester_packet": ("https://www.chescoplanning.org/AboutUs/BoardPackets/2026/04-April.pdf", None),
 "butler": ("https://butlercountypa.gov/AgendaCenter/ViewFile/Agenda/_01212026-661", None),
 "york_lists": ("https://www.ycpc.org/233/Subdivision-Activity-Reports", r"DocumentCenter/View"),
 "dauphin": ("https://www.tcrpc-pa.org/dcpc-meetings", r"\.pdf|ugd"),
 "south_whitehall": ("https://www.southwhitehall.com/home/showpublisheddocument/5836/639107341991170000", None),
 "lower_allen": ("https://www.latwp.org/departments/community_development/subdivision_land_development_plans.php", r"\.pdf|Document|docs"),
}
for name, (url, rx) in SRC.items():
    if not allowed(url): print("SRC", name, "robots blocked"); continue
    if rx is None:
        print("SRC", name, "| direct PDF:", pdfcheck(url)); time.sleep(2); continue
    try:
        r = requests.get(url, timeout=60, headers={"User-Agent": UA})
    except Exception as e: print("SRC", name, "fetch err", str(e)[:80]); continue
    soup = BeautifulSoup(r.text, "html.parser")
    links = []
    for a in soup.find_all("a", href=True):
        h = urljoin(url, a["href"]); t = " ".join(a.get_text(" ").split())[:80]
        if re.search(rx, h, re.I) and h not in [x[0] for x in links]: links.append((h, t))
    print("SRC", name, "status", r.status_code, "links", len(links), "| first:", [t for _, t in links[:6]])
    pdfs = [l for l in links if re.search(r"\.pdf|DocumentCenter/View|ViewFile|getmedia|ugd/|showpublisheddocument", l[0], re.I)]
    for h, t in pdfs[:3]:
        print("   PDF", name, "|", t[:50], "|", pdfcheck(h)); time.sleep(2)
    if name in ("lvpc_portal", "delaware"):
        print("   TEXT", name, " ".join(soup.get_text(" ").split())[:700])
