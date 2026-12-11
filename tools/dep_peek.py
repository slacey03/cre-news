import requests, re, json, time, sys, os
from bs4 import BeautifulSoup
sys.path.insert(0, "tools")
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
def get(u):
    time.sleep(3); return S.get(u, timeout=40)
idx = BeautifulSoup(get("https://boardwalkai.com/development/pennsylvania/").text, "html.parser")
links = {}
for a in idx.find_all("a", href=True):
    m = re.match(r"^(?:https://boardwalkai\.com)?/development/pennsylvania/([a-z0-9-]+)/$", a["href"])
    if m: links[m.group(1)] = a.get_text(" ", strip=True)
print("PLACES", len(links), sum(1 for v in links.values() if v.endswith("County")))
out = {}
for slug, name in sorted(links.items()):
    if not name.endswith("County"): continue
    r = get(f"https://boardwalkai.com/development/pennsylvania/{slug}/")
    soup = BeautifulSoup(r.text, "html.parser"); txt = re.sub(r"\s+", " ", soup.get_text(" "))
    m = re.search(r"([\d,]+)\+? planned projects from public meetings", txt)
    places = re.search(r"All (\d+) places, A to Z", txt)
    plist = []
    sec = txt.split("A to Z Find a place in", 1)
    if len(sec) > 1:
        plist = re.findall(r"([A-Z][A-Za-z.' -]+?) ([\d,]+)\+?(?= [A-Z]| Track)", sec[1].split("Track new projects")[0])
    dl = None
    for s in soup.find_all("script", type="application/ld+json"):
        mm = re.search(r'"contentUrl":"([^"]+)"', s.get_text())
        if mm: dl = mm.group(1)
    out[name] = {"projects": m.group(1) if m else None, "places": places.group(1) if places else None, "list": plist, "data": dl}
    print("CNTY", name, out[name]["projects"], "places", out[name]["places"], plist[:40])
print("DL", out.get("Lehigh County", {}).get("data"))
# our side: projects with activity in the last 12 months, by county
from db import connect
c = connect()
cols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='pipeline'").fetchall()]
print("COLS", cols)
