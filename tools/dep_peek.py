"""Probe (read-only): test page configs (Lock Haven, North Coventry), York/Dauphin county planning pages, State College."""
import sys, re, requests, fitz
sys.path.insert(0, "collectors")
import pagewatch as P
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = requests.Session(); s.headers["User-Agent"] = UA
def get(u):
    for _ in range(3):
        try: return s.get(u, timeout=60)
        except Exception as e: print("E", u, str(e)[:80])
def bigs(u):
    x = get(u)
    if x is None or x.content[:4] != b"%PDF": return f"not pdf {x.headers.get('content-type') if x is not None else ''}"
    doc = fitz.open(stream=x.content, filetype="pdf")
    return f"{doc.page_count}p large={[i for i, p in enumerate(doc) if max(p.rect.width, p.rect.height) > 1000][:12]} | {' '.join(doc[0].get_text().split())[:160]}"
# Lock Haven: headings around the two lists
u = "https://www.lockhavenpa.gov/government/city-council/agenda-minutes"; r = get(u)
soup = BeautifulSoup(r.text, "html.parser")
for h in soup.find_all(re.compile("^h[1-6]$|^summary$|^button$|^strong$")):
    t = " ".join(h.get_text(" ", strip=True).split())
    if t: print("LH H", h.name, t[:80])
for d in sorted(P.find_docs(r.text, u, "Borough Council", {"doc": r"/public/download/files/\d+"}), key=lambda d: d["meeting_date"], reverse=True)[:4]:
    print("LH D", d["meeting_date"], d["kind"], d["title"][:50], d["url"])
print("LH first", bigs("https://www.lockhavenpa.gov/public/download/files/369753"))
print("LH second", bigs("https://www.lockhavenpa.gov/public/download/files/363657"))
# North Coventry
for u in ["https://northcoventrytownship.com/meeting-minutes/", "https://northcoventrytownship.com/bos/pc/"]:
    r = get(u)
    ds = P.find_docs(r.text, u, "Board of Supervisors", {"doc": r"/download/[a-z0-9-]+/?$"})
    print("NC", u, len(ds))
    for d in sorted(ds, key=lambda d: d["meeting_date"], reverse=True)[:5]: print("NC D", d["meeting_date"], d["kind"], d["title"][:50], d["url"])
    for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
        if "/download/" in a["href"]: print("NC A", " ".join(a.get_text(" ", strip=True).split())[:50], a["href"][:120])
if ds: print("NC file", bigs(ds[0]["url"]))
# York County Planning Commission (CivicPlus Document Center)
for u in ["https://ycpc.org/DocumentCenter/Index/30", "https://ycpc.org/AgendaCenter", "https://ycpc.org/Archive.aspx"]:
    r = get(u)
    if r is None: continue
    print("Y", u, r.status_code, len(r.text))
    for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
        t = " ".join(a.get_text(" ", strip=True).split())
        if re.search(r"DocumentCenter/View|Folder|ViewFile|AMID|ADID|Agenda", a["href"]) : print("YA", t[:60], "|", urljoin(u, a["href"])[:140])
# Dauphin / Perry County planning (TCRPC)
for u in ["https://www.tcrpc-pa.org/dcpc-meetings-and-minutes", "https://www.tcrpc-pa.org/pcpc-meetings-and-minutes"]:
    r = get(u)
    if r is None: continue
    ds = P.find_docs(r.text, u, "County Planning Commission", {})
    print("D", u, r.status_code, len(ds))
    for d in sorted(ds, key=lambda d: d["meeting_date"], reverse=True)[:6]: print("DD", d["meeting_date"], d["kind"], d["title"][:50], d["url"][-100:])
    if not ds:
        for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split())
            if re.search(r"agenda|minute|log|review|pdf|2026", t + a["href"], re.I): print("DA", t[:60], "|", urljoin(u, a["href"])[:150])
    pk = [d for d in sorted(ds, key=lambda d: d["meeting_date"], reverse=True) if d["kind"] != "minutes"][:2]
    for d in pk: print("DP", d["meeting_date"], bigs(d["url"]))
# State College
for u in ["https://www.statecollegepa.us/AgendaCenter", "https://www.statecollegepa.us/"]:
    r = get(u)
    if r is None: continue
    print("SC", u, r.status_code, len(r.text))
    for a in BeautifulSoup(r.text, "html.parser").find_all("a", href=True):
        t = " ".join(a.get_text(" ", strip=True).split())
        if re.search(r"civicclerk|agenda|meeting|granicus|legistar|boarddocs|ecode", t + a["href"], re.I): print("SCA", t[:50], "|", urljoin(u, a["href"])[:150])
