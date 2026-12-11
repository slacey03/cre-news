import sys, json, time, urllib.robotparser
from urllib.parse import urlparse
sys.path.insert(0, "tools")
import requests
from db import connect
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
rows = json.load(open("tools/problems.json"))
c = connect()
proj = dict(c.execute("select municipality_key, count(*) from pipeline group by 1").fetchall())
for r in rows:
    site = r["website"] or ""
    res = {"key": r["key"], "projects": proj.get(r["key"], 0)}
    if site:
        if not site.startswith("http"): site = "https://" + site
        h = urlparse(site); base = f"{h.scheme}://{h.netloc}"
        try:
            rb = requests.get(base + "/robots.txt", timeout=25, headers={"User-Agent": UA})
            rp = urllib.robotparser.RobotFileParser(); rp.parse(rb.text.splitlines() if rb.ok else [])
            res["robots_ok"] = rp.can_fetch(UA, site)
        except Exception as e:
            res["robots_ok"] = None; res["robots_err"] = type(e).__name__
        try:
            g = requests.get(site, timeout=30, headers={"User-Agent": UA})
            body = g.text[:4000].lower()
            prot = next((w for w in ("cloudflare", "incapsula", "imperva", "akamai", "sucuri", "captcha", "access denied", "just a moment") if w in body), "")
            res.update(status=g.status_code, protection=prot)
        except Exception as e:
            res.update(status=None, err=type(e).__name__)
    print("LIVE", json.dumps(res))
    time.sleep(1)
