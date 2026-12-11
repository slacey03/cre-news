import sys, os, re, json
sys.path.insert(0, "collectors")
from civicplus import PoliteSession, MUNICIPALITIES
import pagewatch
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
PW = ["brecknock-lancaster", "salem-luzerne", "solebury-bucks", "tobyhanna-monroe", "cranberry-venango", "grove-city-mercer",
      "lehman-pike", "ridley-park-delaware", "tarentum-allegheny", "shamokin-northumberland", "smithfield-monroe", "tredyffrin-chester",
      "west-cocalico-lancaster", "dickson-city-lackawanna", "east-earl-lancaster", "north-coventry-chester", "arnold-westmoreland",
      "south-lebanon-lebanon", "north-sewickley-beaver", "foster-mckean"]
CP = ["manheim-lancaster", "ephrata-lancaster", "upper-darby-delaware", "upper-uwchlan-chester", "ferguson-centre", "west-brandywine-chester",
      "moon-allegheny", "pennsburg-montgomery", "peters-washington", "richland-allegheny", "marshall-allegheny", "south-middleton-cumberland", "swarthmore-delaware"]
sess = {}
def S(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    return sess.setdefault(h, PoliteSession(h))
sites = {s[0]: s for s in pagewatch.SITES}
for k in PW:
    s = sites.get(k)
    if not s: print("PW", k, "not in SITES"); continue
    for page in s[3][:4]:
        u, board, opts = (list(page) + [None])[:3]
        if "{y}" in u: u = u.format(y=2026, m=11)
        try:
            r = S(u).get(u)
            docs = pagewatch.find_docs(r.text, u, board, opts)
            newest = sorted(docs, key=lambda d: d["meeting_date"])[-2:]
            soup = BeautifulSoup(r.text, "html.parser")
            yrs = sorted(set(re.findall(r"20(?:2[5-7])", " ".join(a.get_text(" ") + " " + a["href"] for a in soup.find_all("a", href=True)))))
            print("PW", k, u[:90], r.status_code, len(r.text), "docs", len(docs), "newest", [(d["meeting_date"], d["title"][:40]) for d in newest], "years-in-links", yrs)
            if not docs or newest[-1]["meeting_date"] < "2026-06":
                for a in soup.find_all("a", href=True):
                    t = " ".join(a.get_text(" ", strip=True).split())
                    if re.search(r"2026|agenda|minute", t + a["href"], re.I): print("     ", urljoin(u, a["href"])[:120], "|", t[:50])
        except Exception as e:
            print("PW", k, u[:90], "ERR", str(e)[:120])
cps = {m["key"]: m for m in MUNICIPALITIES}
for k in CP:
    m = cps.get(k)
    if not m: print("CP", k, "missing"); continue
    u = urljoin(m["base"], "/AgendaCenter")
    try:
        r = S(u).get(u)
        print("CP", k, u, "->", r.url, r.status_code, len(r.text), "ViewFile", r.text.count("ViewFile"), "cats", len(re.findall(r'id="cat\d+"', r.text)), "2026", r.text.count("2026"))
    except Exception as e:
        print("CP", k, u, "ERR", str(e)[:150])
