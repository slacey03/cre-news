"""Probe: Boardwalk's public place files for PA and NJ (robots.txt respected, ~1 request/sec). Read-only."""
import os, sys, re, json, time, urllib.robotparser, requests
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com)"
rp = urllib.robotparser.RobotFileParser("https://boardwalkai.com/robots.txt"); rp.read()
def g(u):
    if not rp.can_fetch(UA, u): return None
    time.sleep(0.8); return requests.get(u, headers={"User-Agent": UA}, timeout=60)
first = g("https://boardwalkai.com/data/places/pennsylvania/lehigh.json").json()
def shape(o, d=0):
    if isinstance(o, dict): return {k: shape(v, d+1) if d < 2 else type(v).__name__ for k, v in list(o.items())[:30]}
    if isinstance(o, list): return [shape(o[0], d+1)] if o else []
    return o if not isinstance(o, str) else o[:60]
print("T shape:", json.dumps(shape(first))[:2500])
out = {}
for st in ["pennsylvania", "new-jersey"]:
    page = g(f"https://boardwalkai.com/development/{st}/").text
    places = sorted(set(re.findall(rf'href="/development/{st}/([^"/]+)/"', page)))
    res = []
    for p in places:
        r = g(f"https://boardwalkai.com/data/places/{st}/{p}.json")
        if r is None or r.status_code != 200: continue
        try: d = r.json()
        except Exception: continue
        res.append({"slug": p, "data": {k: v for k, v in d.items() if not isinstance(v, list)}, "n_list": {k: len(v) for k, v in d.items() if isinstance(v, list)}})
    out[st] = res
    print(f"T {st}: {len(places)} place pages, {len(res)} files read")
os.makedirs("out", exist_ok=True); json.dump(out, open("out/bw_places.json", "w"))
for st, res in out.items():
    for x in res[:3]: print("T ex", st, json.dumps(x)[:400])
