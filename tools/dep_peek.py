"""Probe: find town pages that list current land-development projects with plan PDFs (read only)."""
import json, re, sys
from concurrent.futures import ThreadPoolExecutor
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
BASES = json.load(open("tools/peek_bases.json"))
LINK = re.compile(r"(current|pending|active|proposed|recent|approved)\W+(land\W+development|development|subdivision|planning)\W*(projects?|applications?|plans?|submissions?|activity)?"
                  r"|land\W+development\W+(projects?|applications?|plans?|submissions?)|development\W+(projects?|activity|applications?|review)"
                  r"|plans?\W+(under|for)\W+review|subdivision\W+(and|&)\W+land\W+development\W+(projects?|applications?|plans?)|major projects|project updates", re.I)
def scan(item):
    key, base = item
    out = []
    try:
        s = PoliteSession(base); r = s.get(base)
        soup = BeautifulSoup(r.text, "html.parser"); host = urlparse(r.url).netloc
        cands = {}
        for a in soup.find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split())[:80]; u = urljoin(r.url, a["href"]).split("#")[0]
            if urlparse(u).netloc == host and LINK.search(t + " " + u.replace("-", " ")) and not re.search(r"\.pdf|calendar|news", u, re.I):
                cands[u] = t
        for u, t in list(cands.items())[:4]:
            try:
                p = s.get(u); ps = BeautifulSoup(p.text, "html.parser")
                files = {urljoin(u, a["href"]) for a in ps.find_all("a", href=True) if re.search(r"\.pdf|DocumentCenter/View|/files/|getmedia|download", a["href"], re.I)}
                plan = [f for f in files if re.search(r"plan|sketch|site|subdiv|land|lot|prelim|final", f, re.I)]
                sub = [urljoin(u, a["href"]) for a in ps.find_all("a", href=True) if urlparse(urljoin(u, a["href"])).netloc == host and re.search(r"project|development|application", a["href"], re.I)]
                out.append((key, u, t, p.status_code, len(files), len(plan), len(set(sub))))
            except Exception as e:
                out.append((key, u, t, "ERR", str(e)[:60], 0, 0))
    except Exception as e:
        out.append((key, base, "HOME ERR", str(e)[:60], 0, 0, 0))
    return out
with ThreadPoolExecutor(24) as ex:
    for res in ex.map(scan, BASES.items()):
        for row in res:
            if row[2] == "HOME ERR": print("ERR", row); continue
            print("CAND", row, flush=True)
