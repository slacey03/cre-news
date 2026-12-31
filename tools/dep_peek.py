"""Probe: scan PA town department pages (planning/zoning/community development) for current-project plan pages."""
import json, re, sys, time, requests
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
H = {"User-Agent": UA}
sys.path.insert(0, "collectors")
import pagewatch as pw
known = {p[0].split("?")[0].rstrip("/").lower() for s in pw.SITES for p in s[3]}
plan_hosts = {urlparse(p[0]).netloc.replace("www.", "") for s in pw.SITES if s[0].endswith("-plans") for p in s[3]}
towns = json.load(open("registry/pa.json"))
DEPT = re.compile(r"^(planning|zoning|planning (and|&) zoning|community development|land development|subdivision|building (and|&) zoning|codes?( and zoning)?|planning commission|zoning hearing board|development|planning (department|& development|and development)|community (and|&) economic development)$", re.I)
NAV = re.compile(r"(current|pending|proposed|active|recent|approved|under review|ongoing|submitted)\W{0,3}(\w+\W+){0,3}(land development|development|projects|subdivision|applications|plans)\b"
                 r"|land development (projects|applications|plans|submissions|activity)|development (projects|activity|applications|review|updates)|subdivision (and|&) land development (projects|plans|applications|submissions)"
                 r"|plans? (under|for) review|planning (projects|applications)|project (updates|status)|major projects|plan submissions|^projects$", re.I)
BAD = re.compile(r"capital|park|road|bridge|paving|stormwater project|sewer|water main|grant|news|bid|rfp|police|recreation|trail|street|traffic signal|comprehensive", re.I)
PLANWORD = re.compile(r"plan|sketch|site|subdivision|land.?dev|drawing|elevation|preliminary|final|concept|rendering", re.I)
NOTPLAN = re.compile(r"comprehensive|agenda|minutes|budget|ordinance|newsletter|calendar|fee|form|checklist|report|letter|study|schedule|map\b", re.I)
robots = {}
def allowed(u):
    host = urlparse(u).scheme + "://" + urlparse(u).netloc
    if host not in robots:
        rp = RobotFileParser()
        try:
            r = requests.get(host + "/robots.txt", headers=H, timeout=10)
            rp.parse(r.text.splitlines() if r.status_code == 200 else [])
        except Exception:
            rp.parse([])
        robots[host] = rp
    return robots[host].can_fetch(UA, u)
def links(r):
    s = BeautifulSoup(r.text, "html.parser")
    for a in s.find_all("a", href=True):
        yield urljoin(r.url, a["href"]).split("#")[0], " ".join(a.get_text(" ", strip=True).split())
def same(u, r): return urlparse(u).netloc.replace("www.", "") == urlparse(r.url).netloc.replace("www.", "")
def plan_docs(r):
    docs = []
    for h, at in links(r):
        if re.search(r"\.pdf(\?|$)|DocumentCenter/View/\d+|/download|getattachment|ViewFile", h, re.I):
            lab = at + " " + h.rsplit("/", 1)[-1]
            if PLANWORD.search(lab) and not NOTPLAN.search(lab): docs.append(lab[:60])
    return docs
def scan(t):
    out = []
    home = (t.get("urls") or [None])[0]
    if not home: return out
    try:
        if urlparse(home).netloc.replace("www.", "") in plan_hosts: return [("HASPLANS", t["key"])]
        if not allowed(home): return [("ROBOTS", t["key"])]
        r = requests.get(home, headers=H, timeout=15)
        depts = {}; navs = {}
        for u, txt in links(r):
            if not same(u, r) or re.search(r"\.(pdf|docx?)$", u, re.I): continue
            if DEPT.match(txt): depts.setdefault(u, txt)
            elif NAV.search(txt) and not BAD.search(txt) and len(txt) < 70: navs.setdefault(u, txt)
        for u in list(depts)[:4]:
            if not allowed(u): continue
            try: d = requests.get(u, headers=H, timeout=15)
            except Exception: continue
            for v, txt in links(d):
                if same(v, d) and NAV.search(txt) and not BAD.search(txt) and len(txt) < 70 and not re.search(r"\.(pdf|docx?)$", v, re.I):
                    navs.setdefault(v, txt)
        for u, txt in list(navs.items())[:5]:
            if u.split("?")[0].rstrip("/").lower() in known: out.append(("KNOWN", t["key"], u)); continue
            if not allowed(u): continue
            p = requests.get(u, headers=H, timeout=15)
            docs = plan_docs(p)
            yrs = sorted(set(re.findall(r"\b(202[5-7])\b", BeautifulSoup(p.text, "html.parser").get_text(" "))))
            sub = sum(1 for v, _ in links(p) if same(v, p) and urlparse(v).path.startswith(urlparse(p.url).path.rstrip("/") + "/") and len(urlparse(p.url).path) > 2)
            out.append(("CAND", t["key"], t.get("population"), u, txt, len(docs), sub, ",".join(yrs), " ; ".join(docs[:3])))
    except Exception as e:
        out.append(("ERR", t["key"], str(e)[:60]))
    return out
t0 = time.time()
with ThreadPoolExecutor(40) as ex:
    res = [x for r in ex.map(scan, towns) for x in r]
print("scanned", len(towns), "in", int(time.time() - t0), "s")
for x in sorted((x for x in res if x[0] == "CAND"), key=lambda x: -x[5]):
    if (x[5] >= 2 or x[6] >= 3) and ("2026" in x[7] or "2025" in x[7]):
        print("HIT", *x[1:])
from collections import Counter
print(Counter(x[0] for x in res))
