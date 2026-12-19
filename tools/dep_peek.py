"""Probe (read-only): one Berks parcel's location from the county parcel layer on PASDA."""
import requests, json
U = "https://services.pasda.psu.edu/server/rest/services/pasda/BerksCounty/MapServer/6/query"
r = requests.get(U, params={"where": "PROPID='63544318326402'", "outFields": "*", "returnGeometry": "true", "outSR": 4326, "f": "json"},
                 headers={"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"}, timeout=60).json()
for f in r.get("features", []):
    a = f["attributes"]; ring = f["geometry"]["rings"][0]
    xs = [p[0] for p in ring]; ys = [p[1] for p in ring]
    keep = {k: v for k, v in a.items() if k.upper() in ("PROPID","ACREAGE","CALCACRES","DEEDACRES","MUNICIPAL","MUNI","LOCATION","SITEADDR","PROPLOC","LUC","CLASS","ZONING","NAME1")}
    print("T", json.dumps(keep))
    print("T center", round(sum(ys)/len(ys), 6), round(sum(xs)/len(xs), 6), "bbox", round(min(ys),5), round(min(xs),5), round(max(ys),5), round(max(xs),5))
print("T n", len(r.get("features", [])), r.get("error"))
