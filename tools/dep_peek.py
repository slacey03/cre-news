import requests, json
S = "https://services1.arcgis.com/XWDNR4PQlDQwrRCL/ArcGIS/rest/services/ATestParcel/FeatureServer"
r = requests.get(S, params={"f": "json"}, timeout=60).json()
print("LSVC", [(l["id"], l["name"]) for l in r.get("layers", [])])
for l in r.get("layers", []):
    m = requests.get(f"{S}/{l['id']}", params={"f": "json"}, timeout=60).json()
    print("LFIELDS", l["id"], [f["name"] for f in m.get("fields", [])], m.get("maxRecordCount"))
    q = requests.get(f"{S}/{l['id']}/query", params={"f": "json", "where": "1=1", "returnCountOnly": "true"}, timeout=60).json(); print("LCOUNT", l["id"], q)
    q = requests.get(f"{S}/{l['id']}/query", params={"f": "json", "where": "1=1", "outFields": "*", "resultRecordCount": 1, "returnGeometry": "false"}, timeout=60).json()
    print("LSAMPLE", json.dumps(q.get("features"))[:1500])
