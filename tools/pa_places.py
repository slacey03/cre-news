"""Center points for every Pennsylvania township, borough, city and county, from the Census Bureau's public gazetteer files.
Writes registry/pa_places.json, used to pin NewsTracker stories to the town (or county) they're about.

  python tools/pa_places.py
"""
import csv, io, json, os, re, zipfile
import requests

OUT = os.path.join(os.path.dirname(__file__), "..", "registry", "pa_places.json")
BASE = "https://www2.census.gov/geo/docs/maps-data/data/gazetteer/{y}_Gazetteer/{y}_Gaz_{kind}_national.zip"


def rows(kind):
    for y in (2024, 2023, 2022):
        r = requests.get(BASE.format(y=y, kind=kind), timeout=120, headers={"User-Agent": "ZoningTrack (+https://zoningtrack.com)"})
        if r.status_code == 200:
            z = zipfile.ZipFile(io.BytesIO(r.content))
            text = z.read(z.namelist()[0]).decode("latin-1")
            rd = csv.DictReader(io.StringIO(text), delimiter="\t")
            for row in rd:
                yield {k.strip(): (v or "").strip() for k, v in row.items()}
            return
    raise SystemExit(f"could not download the {kind} gazetteer")


counties, fips = {}, {}
for r in rows("counties"):
    if r["USPS"] == "PA":
        name = re.sub(r" County$", "", r["NAME"])
        counties[name] = [round(float(r["INTPTLAT"]), 4), round(float(r["INTPTLONG"]), 4)]
        fips[r["GEOID"][2:5]] = name
towns = {}
for r in rows("cousubs"):
    if r["USPS"] != "PA":
        continue
    county = fips.get(r["GEOID"][2:5])
    name = re.sub(r" (township|borough|city|town)$", "", r["NAME"], flags=re.I).strip().lower()
    if county and name:
        towns[f"{name}|{county}"] = [round(float(r["INTPTLAT"]), 4), round(float(r["INTPTLONG"]), 4)]
json.dump({"source": "U.S. Census Bureau gazetteer files", "counties": counties, "towns": towns}, open(OUT, "w"), separators=(",", ":"))
print(f"{len(counties)} counties, {len(towns)} towns -> {OUT}")
