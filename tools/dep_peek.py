import sys, re, io, time, random, collections, urllib.robotparser
from urllib.parse import urljoin, urlparse
sys.path.insert(0, "tools")
import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader
from db import connect
UA = "ZoningTrack (zoningtrack.com)"
c = connect()
rows = c.execute("""select distinct on (source_page) source_page, county, municipality_key from documents
   where source_page like 'http%%' and meeting_date >= '2026-06-01' order by source_page, meeting_date desc""").fetchall()
collected = {r[0] for r in c.execute("select url from documents where url is not null").fetchall()}
bycounty = collections.defaultdict(list)
for sp, cty, mk in rows: bycounty[cty or "?"].append((sp, mk))
random.seed(11)
sample, seen_m = [], set()
for cty, lst in sorted(bycounty.items(), key=lambda x: -len(x[1])):
    random.shuffle(lst)
    for sp, mk in lst[:4]:
        if mk not in seen_m: sample.append((sp, cty, mk)); seen_m.add(mk)
sample = sample[:85]
print("SOURCEPAGES", len(rows), "COUNTIES", len(bycounty), "SAMPLED", len(sample))
PLAN = re.compile(r"(site|sketch|subdivision|land\s*development|preliminary|final|record|conceptual?|concept|grading|lot\s*line|plot)\s*plans?|plan\s*set|\bplans?\b.*\b(rev|sheet|dated)|drawings?|exhibits?|renderings?", re.I)
PACKET = re.compile(r"packet|attachments?|supporting\s+doc|backup|agenda\s+items?|full\s+agenda", re.I)
robots = {}
def allowed(u):
    h = urlparse(u); base = f"{h.scheme}://{h.netloc}"
    if base not in robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            t = requests.get(base + "/robots.txt", timeout=20, headers={"User-Agent": UA}); rp.parse(t.text.splitlines() if t.ok else [])
        except Exception: rp.parse([])
        robots[base] = rp
    return robots[base].can_fetch(UA, u)
stats = collections.Counter(); per = []; cands = []
for sp, cty, mk in sample:
    if not allowed(sp): stats["robots_blocked"] += 1; continue
    try:
        r = requests.get(sp, timeout=40, headers={"User-Agent": UA})
    except Exception: stats["fetch_err"] += 1; continue
    if not r.ok or "html" not in r.headers.get("content-type", ""): stats["not_html"] += 1; continue
    stats["pages_ok"] += 1
    soup = BeautifulSoup(r.text, "html.parser")
    plan = pack = 0
    for a in soup.find_all("a", href=True):
        txt = " ".join(a.get_text(" ").split())[:120]; href = urljoin(sp, a["href"])
        blob = txt + " " + href
        if href in collected: continue
        is_doc = re.search(r"\.pdf($|\?)|ViewFile|DocumentCenter/View|/download|packet=true|Attachment|Blobdload|GetFile|showpublisheddocument", href, re.I)
        if not is_doc: continue
        if PLAN.search(blob): plan += 1; cands.append(("plan", cty, mk, txt, href))
        elif PACKET.search(blob): pack += 1; cands.append(("packet", cty, mk, txt, href))
    per.append((cty, mk, plan, pack))
    time.sleep(1.5)
print("STATS", dict(stats))
print("TOWNS_WITH_PLAN_LINKS", sum(1 for p in per if p[2]), "WITH_PACKET_LINKS", sum(1 for p in per if p[3]), "EITHER", sum(1 for p in per if p[2] or p[3]), "OF", len(per))
print("LINKS plan", sum(p[2] for p in per), "packet", sum(p[3] for p in per))
bc = collections.defaultdict(lambda: [0, 0])
for cty, mk, pl, pk in per:
    bc[cty][0] += 1; bc[cty][1] += 1 if (pl or pk) else 0
print("BYCOUNTY", sorted(((k, v[1], v[0]) for k, v in bc.items()), key=lambda x: -x[2]))
for p in per:
    if p[2] or p[3]: print("TOWN", p)
random.shuffle(cands)
pick = [x for x in cands if x[0] == "plan"][:14] + [x for x in cands if x[0] == "packet"][:10]
for kind, cty, mk, txt, href in pick:
    res = "?"
    try:
        if not allowed(href): res = "robots"; raise StopIteration
        r = requests.get(href, timeout=60, headers={"User-Agent": UA})
        mb = len(r.content) / 1e6
        if r.content[:4] == b"%PDF":
            pdf = PdfReader(io.BytesIO(r.content)); sz = [(float(p.mediabox.width), float(p.mediabox.height)) for p in pdf.pages]
            res = f"{mb:.1f}MB pages={len(sz)} oversized={sum(1 for w,h in sz if max(w,h) >= 1200)}"
        else: res = f"{mb:.1f}MB not-pdf {r.headers.get('content-type','')[:25]}"
    except StopIteration: pass
    except Exception as e: res = "err " + str(e)[:50]
    print("CAND", kind, cty, mk, "|", res, "|", txt[:70])
    time.sleep(2)
