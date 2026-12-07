"""
Statewide town list: every Pennsylvania municipality (name, type, county, population, Wikipedia article) from
Wikipedia's "List of municipalities in Pennsylvania", minus the towns already in the regional registries.
Writes registry/pa.json, largest towns first. registry/detect.py then finds each site and its platform.
"""
import json, os, re, sys
import requests
from bs4 import BeautifulSoup

sys.path.insert(0, os.path.join(os.path.dirname(__file__)))
from link_projects import statewide_key

HERE = os.path.join(os.path.dirname(__file__), "..", "registry")
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
API = "https://en.wikipedia.org/w/api.php?action=parse&page=List_of_municipalities_in_Pennsylvania&prop=text&format=json&formatversion=2"

html = requests.get(API, headers={"User-Agent": UA}, timeout=60).json()["parse"]["text"]
soup = BeautifulSoup(html, "html.parser")
known = set()
for f in ("lehigh_valley.json", "berks.json", "southeast.json"):
    for m in json.load(open(os.path.join(HERE, f))):
        known.add(m["key"])
        known.add(statewide_key(m["name"], m["county"].lower())[0])   # Lehigh Valley keys carry no county suffix

out, seen = [], set()
for table in soup.select("table.wikitable"):
    heads = [th.get_text(" ", strip=True).lower() for th in table.select("tr th")]
    if not any("municipality" in h for h in heads) or not any("county" in h for h in heads):
        continue
    for tr in table.select("tr"):
        tds = tr.find_all(["td", "th"])
        if len(tds) < 4 or tr.find("th", attrs={"scope": "col"}):
            continue
        cells = [td.get_text(" ", strip=True) for td in tds]
        # Rank | Municipality | County | Population | ...
        mi = 1 if re.fullmatch(r"\d+", cells[0] or "") else 0
        raw = re.sub(r"[†^*‡§]+", "", cells[mi]).strip()
        county = re.sub(r"[†^*‡§]+", "", cells[mi + 1]).strip()
        pop = int(re.sub(r"\D", "", cells[mi + 2]) or 0)
        if not raw or not county or county.lower() == "county":
            continue
        a = tds[mi].find("a", href=True)
        m = re.match(r"(.+?)\s+(city|borough|town|township)$", raw, re.I)
        base, typ = (m.group(1), m.group(2).lower()) if m else (raw, "township")
        name = f"City of {base}" if typ == "city" else f"{base} {typ.title()}"
        key, _ = statewide_key(f"{base} {typ}", county.lower())
        if not key or key in seen:
            continue
        seen.add(key)
        if key in known:
            continue
        out.append(dict(key=key, name=name, county=county, type=typ, population=pop, urls=[],
                        wiki_href=("https://en.wikipedia.org" + a["href"]) if a and a["href"].startswith("/wiki/") else ""))

out.sort(key=lambda m: -m["population"])
json.dump(out, open(os.path.join(HERE, "pa.json"), "w"), indent=1)
print(f"{len(out)} municipalities outside the regional registries ({len(seen)} statewide)")
for m in out[:15]:
    print(f"  {m['population']:>9,}  {m['name']}, {m['county']}  [{m['key']}]  {m['wiki_href'][-50:]}")
