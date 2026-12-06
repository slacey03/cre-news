import requests, json
L = "https://gis.lehighcounty.org/arcgis/rest/services/EmergencyManagement/"
def cand(svc, a):
    rr = requests.get(L + svc + "/GeocodeServer/findAddressCandidates", params={"f": "json", "SingleLine": a, "outFields": "Addr_type,AddNum,StName,StType,Nbrhd,Subregion,Score,Match_addr,Loc_name", "maxLocations": 3, "outSR": 4326}, timeout=60)
    try: r = rr.json()
    except Exception: return ["HTTP", rr.status_code, rr.text[:120]]
    return [(c["score"], c["attributes"]["Addr_type"], c["attributes"]["Loc_name"], c["attributes"]["Match_addr"], c["attributes"].get("Nbrhd"), c["attributes"].get("Subregion"), round(c["location"]["y"], 6), round(c["location"]["x"], 6)) for c in r.get("candidates", [])]
r0 = requests.get(L + "StateWideSSAPRCL_Locator/GeocodeServer", params={"f": "json"}, timeout=60); print("SWINFO", r0.status_code, r0.text[:300])
for a in ["669 Washington St, Easton, PA", "669 Washington St, Easton, PA 18042", "3701 Corriere Rd, Easton, PA", "2203 Lancaster Pike, Reading, PA", "7660 Imperial Way, Allentown, PA", "1 Fake Nowhere Rd, Easton, PA"]:
    for svc in ["StateWideSSAPRCL_Locator"]:
        print("CAND", svc[:9], a, "->", cand(svc, a))
