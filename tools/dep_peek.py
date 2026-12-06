import requests, re
B = "https://services.pasda.psu.edu/server/rest/services/pasda"
r = requests.get(B + "?f=json", timeout=60).json()
svcs = [s["name"].split("/")[-1] for s in r.get("services", []) if s["type"] == "MapServer"]
counties = [s for s in svcs if s.endswith("County")]
print("NSVC", len(svcs), "COUNTIES", len(counties))
for s in counties:
    try:
        L = requests.get(f"{B}/{s}/MapServer/layers?f=json", timeout=60).json().get("layers", [])
    except Exception as e:
        print("ERR", s, e); continue
    hits = [f"{l['id']}:{l['name']}" for l in L if re.search(r"address|ssap|structure", l["name"], re.I)]
    print("CTY", s, "|", "; ".join(hits) or "-")
lc = requests.get("https://gis.lehighcounty.org/arcgis/rest/services/EmergencyManagement/SSAP_Composite_Geocoder/GeocodeServer/findAddressCandidates",
                  params={"SingleLine": "7660 Imperial Way, Allentown, PA", "f": "json", "outFields": "*", "maxLocations": 3}, timeout=60)
print("LEHIGH", lc.status_code, lc.text[:700])
