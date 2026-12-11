import sys, re
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
import pagewatch
from urllib.parse import urlparse
sess = {}
def S(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    return sess.setdefault(h, PoliteSession(h))
sites = {s[0]: s for s in pagewatch.SITES}
for k in ["carlisle-cumberland", "rapho-lancaster", "blakely-lackawanna", "pocono-monroe", "punxsutawney-jefferson"]:
    key, name, county, pages = sites[k]; found = []
    for page in pages[:6]:
        u, board, opts = (list(page) + [None])[:3]
        if "{y}" in u: u = u.format(y=2026, m=11)
        if (opts or {}).get("follow"): continue
        try: found += pagewatch.find_docs(S(u).get(u).text, u, board, opts)
        except Exception as e: print("   ERR", u, str(e)[:100])
    new = sorted(found, key=lambda x: x["meeting_date"])
    print("SITE", k, len(found), [(d["meeting_date"], d["board"][:14]) for d in new[-3:]])
    if new:
        d = new[-1]
        try: rr = S(d["url"]).get(d["url"]); print("   GET", rr.status_code, rr.content[:5], len(rr.content), d["url"][:110])
        except Exception as e: print("   GET ERR", str(e)[:150])
for u in ["https://www.doylestownpa.org/", "https://doylestownpa.org/", "https://www.swarthmorepa.org/", "https://www.fallstwp.com/", "https://www.lmt.org/",
          "https://www.northamptontownship.com/", "https://www.hilltown.org/", "https://www.ustwp.org/", "https://www.lehighcounty.org/"]:
    try:
        r = S(u).get(u); print("HOST", u, r.status_code, len(r.text), r.url)
    except Exception as e:
        print("HOST", u, "ERR", str(e)[:160])
