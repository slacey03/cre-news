"""Probe: Boardwalk coverage by state and the place list on their state pages (robots.txt checked). Read-only."""
import os, sys, csv, io, re, json, urllib.robotparser, requests, time
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com)"
rp = urllib.robotparser.RobotFileParser("https://boardwalkai.com/robots.txt"); rp.read()
g = lambda u: requests.get(u, headers={"User-Agent": UA}, timeout=60) if rp.can_fetch(UA, u) else None
rows = list(csv.DictReader(io.StringIO(g("https://boardwalkai.com/data/coverage.csv").text)))
want = ["Pennsylvania", "New Jersey", "New York", "Delaware", "Maryland", "Ohio", "Virginia", "West Virginia", "Connecticut", "Massachusetts"]
for r in rows:
    if r["State"] in want or r["State"] == "United States":
        print(f"T {r['State']:15s} projects {r['Projects']:>7s} | cities w/ projects {r['Cities with projects']:>5s} of {r['Cities checked']:>5s} checked | counties {r['Counties with projects']}/{r['Counties checked']} | top type {r['Most common type']} | as of {r['Data as of']}")
u = "https://boardwalkai.com/development/pennsylvania/"
resp = g(u); print("T PA state page:", resp.status_code if resp is not None else "robots-blocked", len(resp.text) if resp is not None else 0)
if resp is not None:
    links = sorted(set(re.findall(r'href="(/development/pennsylvania/[^"/]+/)"', resp.text)))
    print("T PA place links:", len(links), links[:12])
    txt = re.sub(r"<[^>]+>", " ", resp.text); txt = re.sub(r"\s+", " ", txt)
    print("T PA page text:", txt[:1500])
    js = g("https://boardwalkai.com/data/places/pennsylvania/lehigh.json")
    print("T place json:", js.status_code if js is not None else "blocked", (js.text[:900] if js is not None and js.status_code == 200 else ""))
