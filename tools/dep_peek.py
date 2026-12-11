import requests, json, re
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack collector (hello@zoningtrack.com)"
B = "https://services.pasda.psu.edu/server/rest/services/pasda"
d = S.get(B, params={"f": "json"}, timeout=60).json()
svcs = [s for s in d.get("services", [])]
print("PASDA services", len(svcs))
out = {}
for s in svcs:
    name = s["name"].split("/")[-1]; t = s["type"]
    if not re.search(r"County|Cnty", name): continue
    u = f"{B}/{name}/{t}"
    try:
        j = S.get(u, params={"f": "json"}, timeout=40).json()
        lyr = [(l["id"], l["name"]) for l in j.get("layers", []) if re.search(r"parcel|tax|assess|propert|lot", l["name"], re.I)]
        for lid, ln in lyr[:3]:
            m = S.get(f"{u}/{lid}", params={"f": "json"}, timeout=40).json()
            f = [x["name"] for x in m.get("fields", []) or []]
            own = [x for x in f if re.search(r"own|name", x, re.I)]
            print("PASDA", name, t, lid, ln, "| geom", m.get("geometryType"), "| maxRec", m.get("maxRecordCount"), "| owner-ish", own[:6], "| n", len(f))
    except Exception as e:
        print("PASDA", name, "ERR", str(e)[:80])
