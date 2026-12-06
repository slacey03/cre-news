import requests, json
def j(u, **p):
    try:
        r = requests.get(u, params={"f": "json", **p}, timeout=60); return r.json()
    except Exception as e:
        return {"ERR": str(e)[:200]}
# Lehigh county server catalog
L = "https://gis.lehighcounty.org/arcgis/rest/services"
root = j(L); print("LROOT", root.get("folders"), [s["name"] for s in root.get("services", [])])
for f in root.get("folders", []):
    s = j(f"{L}/{f}"); print("LFOLDER", f, [x["name"] + ":" + x["type"] for x in s.get("services", [])])
# Lehigh geocoder full candidate
g = j(L + "/EmergencyManagement/SSAP_Composite_Geocoder/GeocodeServer/findAddressCandidates",
      SingleLine="7660 Imperial Way, Allentown, PA", outFields="*", maxLocations=3, outSR=4326)
print("LGEO", json.dumps(g)[:1500])
# Berks fields + sample
B = "https://services.pasda.psu.edu/server/rest/services/pasda/BerksCounty/MapServer/0"
m = j(B); print("BFIELDS", [f["name"] for f in m.get("fields", [])], m.get("maxRecordCount"))
q = j(B + "/query", where="1=1", outFields="*", resultRecordCount=2, outSR=4326); print("BSAMPLE", json.dumps(q.get("features"))[:1200])
print("BCOUNT", j(B + "/query", where="1=1", returnCountOnly="true"))
# Northampton guesses
for u in ["https://gis.norcopa.gov/arcgis/rest/services", "https://gis.northamptoncounty.org/arcgis/rest/services",
          "https://maps.norcopa.gov/arcgis/rest/services", "https://gis.norcopa.gov/server/rest/services",
          "https://ncgis.norcopa.gov/arcgis/rest/services"]:
    r = j(u); print("NORCO", u, str(r)[:300])
