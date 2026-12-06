import requests, json
L = "https://gis.lehighcounty.org/arcgis/rest/services/EmergencyManagement/"
def cand(svc, a):
    r = requests.get(L + svc + "/GeocodeServer/findAddressCandidates", params={"f": "json", "SingleLine": a, "outFields": "Addr_type,AddNum,StName,StType,Nbrhd,Subregion,Score,Match_addr,Loc_name", "maxLocations": 3, "outSR": 4326}, timeout=60).json()
    return [(c["score"], c["attributes"]["Addr_type"], c["attributes"]["Loc_name"], c["attributes"]["Match_addr"], c["attributes"].get("Nbrhd"), c["attributes"].get("Subregion"), round(c["location"]["y"], 6), round(c["location"]["x"], 6)) for c in r.get("candidates", [])]
info = requests.get(L + "StateWideSSAPRCL_Locator/GeocodeServer", params={"f": "json"}, timeout=60).json()
print("SWINFO", info.get("serviceDescription", "")[:300], [f["name"] for f in info.get("candidateFields", [])][:60])
for a in ["669 Washington St, Easton, PA", "3700 Easton Ave, Bethlehem, PA", "2203 Lancaster Pike, Reading, PA", "7660 Imperial Way, Allentown, PA", "1 Fake Nowhere Rd, Easton, PA"]:
    for svc in ["StateWideSSAPRCL_Locator", "SSAP_Composite_Geocoder"]:
        print("CAND", svc[:9], a, "->", cand(svc, a))
