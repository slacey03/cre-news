"""Probe: compare Boardwalk's public place files (PA, NJ) with ZoningTrack's own counts. robots.txt respected, ~1 req/sec. Read-only."""
import os, sys, re, json, time, collections, urllib.robotparser, requests
from urllib.parse import urlparse
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com)"
rp = urllib.robotparser.RobotFileParser("https://boardwalkai.com/robots.txt"); rp.read()
def g(u):
    if not rp.can_fetch(UA, u): return None
    time.sleep(0.7); return requests.get(u, headers={"User-Agent": UA}, timeout=60)
conn = connect()
ours_c = dict(conn.execute("select county, count(*) from pipeline where last_seen >= current_date - 365 and category not in ('residential minor','property maintenance') group by 1").fetchall())
ours_m = collections.Counter()
for m, c, n in conn.execute("select lower(municipality), county, count(*) from pipeline where last_seen >= current_date - 365 and category not in ('residential minor','property maintenance') group by 1,2"):
    base = re.sub(r"^(city|borough|township|town) of |\s+(township|borough|city|town)$", "", m or "").strip()
    ours_m[base] += n
def total(d):
    for k in d.get("keyNumbers") or []:
        if re.search(r"project", k.get("label", ""), re.I): return k.get("value")
    return sum(t.get("projects", 0) for t in d.get("byType") or [])
for st in ["pennsylvania", "new-jersey"]:
    page = g(f"https://boardwalkai.com/development/{st}/").text
    places = sorted(set(re.findall(rf'href="/development/{st}/([^"/]+)/"', page)))
    rows, src = [], collections.Counter()
    for p in places:
        r = g(f"https://boardwalkai.com/data/places/{st}/{p}.json")
        if r is None or r.status_code != 200: continue
        d = r.json(); pl = d.get("place", {})
        for s in d.get("samples") or []:
            if s.get("source"): src[urlparse(s["source"]).netloc.replace("www.", "")] += 1
        rows.append((pl.get("kind"), pl.get("name"), total(d), d.get("keyNumbers")))
    kinds = collections.Counter(k for k, *_ in rows)
    print(f"T == {st}: {len(rows)} places ({dict(kinds)}); keyNumbers example: {rows[0][3]}")
    print("T  top sources in their samples:", src.most_common(15))
    if st == "pennsylvania":
        cnt = [(n, t) for k, n, t, _ in rows if k == "county"]
        cnt.sort(key=lambda x: -(x[1] or 0))
        print("T  counties (theirs vs ours, 12 mo):")
        for n, t in cnt:
            c = n.replace(" County", ""); print(f"T    {c:15s} them {t:>6} | us {ours_c.get(c, 0):>6}")
        cities = sorted([(n, t) for k, n, t, _ in rows if k != "county"], key=lambda x: -(x[1] or 0))
        print(f"T  cities/towns they have pages for: {len(cities)}")
        for n, t in cities[:40]:
            print(f"T    {n:25s} them {t:>5} | us {ours_m.get(n.lower(), 0):>5}")
    else:
        tot = sum(t or 0 for k, n, t, _ in rows if k == "county"); print("T  NJ county totals sum:", tot)
        for k, n, t, _ in sorted(rows, key=lambda x: -(x[2] or 0))[:25]: print(f"T    {k:6s} {n:28s} {t}")
