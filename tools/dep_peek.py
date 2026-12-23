"""Probe: candidate township plan pages -> how many posted files, and are they plan sheets?"""
import sys, os, re, io, requests, urllib.robotparser
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
import pymupdf as fitz
H = {"User-Agent": UA}
C = """https://www.forkstownship.org/200/Current-Projects
https://www.easton-pa.com/255/Current-Projects
https://www.lowermac.com/470/Subdivision-Land-Development-Projects---
https://www.lowermac.com/473/Subdivision-Land-Development-Projects
https://www.limerickpa.org/337/Land-Development-Projects-Under-Review
https://www.limerickpa.org/365/Land-Development-Projects-Approved
https://www.whitpaintownship.org/162/PendingActive-Subdivision-and-Land-Devel
https://www.bristoltwppa.gov/420/Current-Land-Developments
https://www.marpletwp.com/182/Proposed-Township-Development-Projects
https://www.phoenixville.org/2962/Development-Projects
https://www.westnorritontwp.org/387/Development-Projects
https://www.westnorritontwp.org/398/Development-Projects
https://www.twp.antrim.pa.us/261/Plans-Under-Review
https://www.findlay.pa.us/417/Current-Land-Development
https://www.oxfordboro.org/314/Land-Development-Projects-Under-Review
https://schuylkilltwp.org/199/Current-Projects
https://www.carrollvalley.gov/1424/Current-Projects
https://www.millvalepa.com/1382/Current-Projects
https://www.kennett.pa.us/233/Subdivision-Land-Developments
https://www.upperuwchlan-pa.gov/271/Subdivision-and-Land-Development-Project
https://www.lowerprovidence.org/555/Subdivision-Land-Development
https://www.westlampeter.com/2154/Planning-Land-Development
https://southfayettepa.com/555/Land-Development
https://www.northfayettepa.gov/174/Land-Development-Approval
https://www.centrecountypa.gov/633/Subdivision-Land-Development-Reports
https://www.butlercountypa.gov/283/Plans-Subdivisions
https://www.whitemarshtwp.org/634/2025-Subdivision-Land-Development-List
https://www.hampton-pa.gov/241/Land-Development
https://www.plumboro.com/464/Land-Development
https://www.shaler.org/453/SubdivisionLand-Development
https://www.uppergwynedd.org/1217/Subdivision-Land-Development
https://www.mediaborough.com/168/Subdivision-Land-Development
https://www.birminghamtownship.org/1204/SubdivisionLand-Development
https://www.township.north-huntingdon.pa.us/456/Subdivision-Land-Development
https://lancastercountyplanning.org/140/Subdivision-Land-Development-Reviews""".split()
rps = {}
def ok(u):
    b = "{0.scheme}://{0.netloc}".format(urlparse(u))
    if b not in rps:
        rp = urllib.robotparser.RobotFileParser()
        try: rp.parse(requests.get(b + "/robots.txt", timeout=20, headers=H).text.splitlines())
        except Exception: rp.parse([])
        rps[b] = rp
    return rps[b].can_fetch(UA, u)
for u in C:
    try:
        if not ok(u): print("ROBOTS", u); continue
        r = requests.get(u, timeout=40, headers=H); s = BeautifulSoup(r.text, "html.parser")
        main = s.select_one("#moduleContent, .moduleContentNew, main") or s
        L = [(" ".join(a.get_text(" ", strip=True).split())[:70], urljoin(u, a["href"])) for a in main.find_all("a", href=True)]
        D = [l for l in L if re.search(r"DocumentCenter/View/\d+|\.pdf", l[1], re.I)]
        sub = [l for l in L if re.search(r"/\d{3,4}/", l[1]) and urlparse(l[1]).netloc == urlparse(u).netloc and l[1] != u]
        print(f"PAGE {u} {r.status_code} files={len(D)} subpages={len(sub)}")
        for l in D[:8]: print("   F", l)
        for l in sub[:6]: print("   S", l)
        for t, f in D[:2]:
            if not ok(f): continue
            b = requests.get(f, timeout=90, headers=H).content
            if b[:4] == b"%PDF":
                d = fitz.open(stream=b, filetype="pdf")
                big = sum(1 for p in d if max(p.rect.width, p.rect.height) >= 1200)
                print(f"     PDF {t[:40]}: {len(b)//1000} KB, {len(d)} pages, {big} large sheets")
    except Exception as e: print("ERR", u, str(e)[:120])
