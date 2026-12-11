import sys, re, os
sys.path.insert(0, "collectors")
os.environ["LOOKBACK_DAYS"] = "190"
from civicplus import PoliteSession
import pagewatch
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
sess = {}
def S(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    return sess.setdefault(h, PoliteSession(h))
r = S("https://ephrataboro.org").get("https://ephrataboro.org/AgendaCenter")
soup = BeautifulSoup(r.text, "html.parser")
t = soup.select_one("table[id^=table]")
print("EPH table id", t.get("id") if t else None)
if t:
    for prev in list(t.find_all_previous(limit=12)):
        print("   PREV", prev.name, {k: v for k, v in prev.attrs.items() if k in ("id", "class", "aria-controls")}, prev.get_text(" ", strip=True)[:50])
print("EPH h2 attrs", [ (h.get_text(strip=True)[:25], dict(h.attrs)) for h in soup.find_all("h2")[2:5]])
for u in ["https://www.twp.ferguson.pa.us/DocumentCenter/Index/338", "https://www.upperuwchlan-pa.gov/Archive.aspx?AMID=56"]:
    r = S(u).get(u); s2 = BeautifulSoup(r.text, "html.parser")
    links = [(urljoin(u, a["href"]), a.get_text(" ", strip=True)[:50]) for a in s2.find_all("a", href=True) if re.search(r"DocumentCenter/View|ADID|\.pdf", a["href"], re.I)]
    print("PG", u, r.status_code, len(r.text), len(links), "ajax" if "Document_AjaxBinding" in r.text or "documentcenter" in r.text.lower() else "")
    for l in links[:10]: print("     ", l)
# Tredyffrin + Tarentum through the real collector code paths, without downloading files
sites = {s[0]: s for s in pagewatch.SITES}
for k in ["tredyffrin-chester", "tarentum-allegheny", "tobyhanna-monroe", "smithfield-monroe", "caernarvon-berks", "robeson-berks", "west-reading-berks"]:
    key, name, county, pages = sites[k]
    found = []
    seen = set()
    for page in pages:
        u, board, opts = (list(page) + [None])[:3]
        us = [u.format(y=y) for y in (2026, 2025)] if "{y}" in u else [u]
        for u2 in us:
            try:
                r = S(u2).get(u2)
                if (opts or {}).get("follow"):
                    rx = re.compile(opts["follow"], re.I); s3 = BeautifulSoup(r.text, "html.parser"); n = 0
                    for a in s3.find_all("a", href=True):
                        l = urljoin(u2, a["href"]).split("#")[0]
                        when = pagewatch.parse_date(l)
                        if rx.search(l) and l not in seen and when and "2026-07" <= when.isoformat() <= "2026-12-31" and n < 3:
                            seen.add(l); n += 1
                            inner = {x: y for x, y in opts.items() if x != "follow"}
                            found += pagewatch.find_docs(S(l).get(l).text, l, board, inner, fallback_date=when)
                else:
                    found += pagewatch.find_docs(r.text, u2, board, opts)
            except Exception as e:
                print("   ERR", u2, str(e)[:100])
    new = sorted(found, key=lambda x: x["meeting_date"])
    print("SITE", k, len(found), [(d["meeting_date"], d["board"][:12], d["url"][-45:]) for d in new[-4:]])
    if new:   # can the newest file actually be downloaded?
        d = new[-1]
        try:
            rr = S(d["url"]).get(d["url"]); print("   GET", rr.status_code, rr.content[:5], len(rr.content))
        except Exception as e:
            print("   GET ERR", str(e)[:150])
