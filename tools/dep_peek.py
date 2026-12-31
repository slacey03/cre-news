"""Probe: scan PA town homepages for current-project / plan pages."""
import json, re, sys, time, requests
from urllib.parse import urljoin, urlparse
from urllib.robotparser import RobotFileParser
from concurrent.futures import ThreadPoolExecutor
from bs4 import BeautifulSoup
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
H = {"User-Agent": UA}
sys.path.insert(0, "collectors")
import pagewatch as pw
known = set()
for s in pw.SITES:
    for p in s[3]:
        known.add(p[0].split("?")[0].rstrip("/").lower())
towns = json.load(open("registry/pa.json"))
NAV = re.compile(r"(current|pending|proposed|active|recent|approved|under review|ongoing)\W{0,3}(\w+\W+){0,3}(land development|development|projects|subdivision|applications|plans)\b"
                 r"|land development (projects|applications|plans|submissions|activity)|development (projects|activity|applications|review)|subdivision (and|&) land development (projects|plans|applications)"
                 r"|plans? (under|for) review|planning (projects|applications)|project (updates|status)|major projects", re.I)
BAD = re.compile(r"capital|park|road|bridge|paving|stormwater project|sewer|water main|grant|news|bid|rfp|police|recreation|trail|street|traffic signal", re.I)
PLANWORD = re.compile(r"plan|sketch|site|subdivision|land.?dev|drawing|elevation|preliminary|final|concept", re.I)
NOTPLAN = re.compile(r"comprehensive|agenda|minutes|budget|ordinance|newsletter|calendar|fee|form|application form|checklist|report|letter|study", re.I)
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
def scan(t):
    out = []
    for home in (t.get("urls") or [])[:1]:
        try:
            if not allowed(home): return [("ROBOTS", t["key"], home)]
            r = requests.get(home, headers=H, timeout=15)
            s = BeautifulSoup(r.text, "html.parser")
            cands = {}
            for a in s.find_all("a", href=True):
                txt = " ".join(a.get_text(" ", strip=True).split())
                if len(txt) > 70 or not NAV.search(txt) or BAD.search(txt): continue
                u = urljoin(r.url, a["href"]).split("#")[0]
                if urlparse(u).netloc.split(":")[0].replace("www.", "") != urlparse(r.url).netloc.replace("www.", ""): continue
                if re.search(r"\.(pdf|docx?)$", u, re.I): continue
                cands[u] = txt
            for u, txt in list(cands.items())[:3]:
                if u.split("?")[0].rstrip("/").lower() in known:
                    out.append(("KNOWN", t["key"], u, txt)); continue
                if not allowed(u): out.append(("ROBOTS", t["key"], u)); continue
                p = requests.get(u, headers=H, timeout=15)
                ps = BeautifulSoup(p.text, "html.parser")
                docs = []; sub = 0
                for a in ps.find_all("a", href=True):
                    h = urljoin(p.url, a["href"]); at = " ".join(a.get_text(" ", strip=True).split())
                    if re.search(r"\.pdf(\?|$)|DocumentCenter/View/\d+|/download|getattachment|ViewFile", h, re.I):
                        lab = at + " " + h.rsplit("/", 1)[-1]
                        if PLANWORD.search(lab) and not NOTPLAN.search(lab): docs.append(lab[:70])
                    elif urlparse(h).netloc == urlparse(p.url).netloc and urlparse(h).path.startswith(urlparse(p.url).path.rstrip("/") + "/"):
                        sub += 1
                yrs = sorted(set(re.findall(r"\b(202[4-7])\b", ps.get_text(" "))))
                out.append(("CAND", t["key"], t.get("population"), u, txt, len(docs), sub, ",".join(yrs), " ; ".join(docs[:4])))
        except Exception as e:
            out.append(("ERR", t["key"], str(e)[:80]))
    return out
t0 = time.time()
with ThreadPoolExecutor(32) as ex:
    res = [x for r in ex.map(scan, towns) for x in r]
print("scanned", len(towns), "in", int(time.time() - t0), "s")
for x in res:
    if x[0] == "CAND" and (x[5] >= 2 or x[6] >= 3) and "2026" in x[7] or (x[0] == "CAND" and x[5] >= 4):
        print("HIT", *x[1:])
print("known", sum(1 for x in res if x[0] == "KNOWN"), "robots", sum(1 for x in res if x[0] == "ROBOTS"), "err", sum(1 for x in res if x[0] == "ERR"),
      "cand", sum(1 for x in res if x[0] == "CAND"))
for x in res:
    if x[0] == "CAND" and not (x[5] >= 2 or x[6] >= 3): print("WEAK", *x[1:6])
