"""Probe: candidate plans-under-review pages (robots.txt checked). Read-only."""
import re, sys, urllib.robotparser, requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
sys.path.insert(0, "collectors")
from civicplus import UA

_rp = {}
def allowed(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    if h not in _rp:
        rp = urllib.robotparser.RobotFileParser()
        try:
            r = requests.get(h + "/robots.txt", headers={"User-Agent": UA}, timeout=30)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception as e: print("robots err", h, e); rp.parse([])
        _rp[h] = rp
    return _rp[h].can_fetch(UA, u)

DOC = re.compile(r"\.pdf($|\?)|DocumentCenter/View|Archive\.aspx\?ADID|/media/\d+/|/files/|drive\.google|dropbox|ShowDocument|download", re.I)
def dump(u, depth=0, maxdocs=30):
    if not allowed(u): print("BLOCKED by robots:", u); return []
    try: r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    except Exception as e: print("ERR", u, str(e)[:120]); return []
    print(("  " * depth) + f"### {r.status_code} {u} -> {r.url} len={len(r.text)}")
    if r.status_code != 200: return []
    soup = BeautifulSoup(r.text, "html.parser")
    main = soup.find("main") or soup.find(id=re.compile("content|main", re.I)) or soup
    docs, subs = [], []
    for a in main.find_all("a", href=True):
        h = urljoin(r.url, a["href"].strip()).split("#")[0]; t = " ".join(a.get_text(" ").split())[:80]
        if DOC.search(h): docs.append((t, h))
        elif urlparse(h).netloc == urlparse(r.url).netloc and h != r.url: subs.append((t, h))
    docs = list(dict.fromkeys(docs))
    print(("  " * depth) + f"  docs={len(docs)}")
    for t, h in docs[:maxdocs]: print(("  " * depth) + "   D", t, "|", h[:150])
    return list(dict.fromkeys(subs))

PAGES = ["https://www.manheimtownship.org/1547/Proposed-Development-Projects-Under-Revi",
         "https://www.cranberrytownship.org/610",
         "https://buckinghampa.org/information/proposed-development/",
         "https://www.plumstead.org/plan-development.html",
         "https://www.middletownbucks.org/Businesses/General-Info/Land-Development",
         "https://lmt.org/departments/community-development/",
         "https://www.lowerprovidence.org/node/394",
         "https://www.uppergwynedd.org/node/18721",
         "https://franconiatownship.org/details/land-development",
         "https://eastcoventry-pa.gov/planning-zoning"]
for u in PAGES:
    subs = dump(u)
    # project sub-pages (one page per project): show a few
    proj = [(t, h) for t, h in subs if re.search(r"plan|develop|subdiv|project|site|apartment|warehouse|center|commons|phase", t + " " + h, re.I)
            and not re.search(r"comprehensive|ordinance|zoning map|calendar|contact|login|facebook|twitter", t + h, re.I)]
    print("  subpages(project-ish):", len(proj))
    for t, h in proj[:40]: print("   S", t, "|", h[:140])
    for t, h in proj[:3]: dump(h, 1, 8)
