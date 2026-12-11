import requests, re, json
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (hello@zoningtrack.com)"
SV = {
 "DE parcels": "https://enterprise.firstmap.delaware.gov/arcgis/rest/services/PlanningCadastre/DE_StateParcels/FeatureServer",
 "DE PLUS plans": "https://imagery.firstmap.delaware.gov/imagery/rest/services/PLUS/PLUS_Plans/ImageServer",
 "NJ parcels": "https://services2.arcgis.com/XVOqAjTOJ5P6ngMu/arcgis/rest/services/Parcels_Composite_NJ_WM/FeatureServer/0",
 "NY parcels": "https://gisservices.its.ny.gov/arcgis/rest/services/NYS_Tax_Parcels_Public/FeatureServer/1",
 "VA parcels": "https://gismaps.vdem.virginia.gov/arcgis/rest/services/VA_Base_Layers/VA_Parcels/FeatureServer/0",
 "WV parcels (WVDOT copy)": "https://gis.transportation.wv.gov/arcgis/rest/services/Economic/MapServer/5",
 "OH address points": "https://maps.ohio.gov/arcgis/rest/services/Hosted/Ohio_Statewide_LBRS_Address_Points/FeatureServer/0",
}
for k, u in SV.items():
    try:
        j = S.get(u, params={"f": "json"}, timeout=60).json()
        if "layers" in j and "fields" not in j:   # service root: open the first layer
            lid = j["layers"][0]["id"]; u2 = f"{u}/{lid}"; j = S.get(u2, params={"f": "json"}, timeout=60).json()
        f = [x["name"] for x in j.get("fields") or []]
        own = [x for x in f if re.search(r"own|name", x, re.I)]
        addr = [x for x in f if re.search(r"addr|situs|loc|street|house", x, re.I)]
        n = ""
        try:
            q = S.get((u2 if 'u2' in dir() and k != "DE PLUS plans" else u) + "/query", params={"where": "1=1", "returnCountOnly": "true", "f": "json"}, timeout=90).json(); n = q.get("count")
        except Exception: pass
        print("SVC", k, "| type", j.get("type") or j.get("serviceDataType"), "| geom", j.get("geometryType"), "| count", n, "| owner/name fields", own[:6], "| address fields", addr[:6], "| maxRec", j.get("maxRecordCount"), "| err", (j.get("error") or {}).get("message"))
        if k == "DE PLUS plans":
            print("   PLUS", {x: j.get(x) for x in ("name", "description", "pixelType", "bandCount", "extent")} if j else None)
        u2 = None
    except Exception as e:
        print("SVC", k, "EXC", str(e)[:150])
# sample an owner value from each that has one (not printed in full: just whether it's filled or redacted)
for k, u, fld in [("NJ parcels", SV["NJ parcels"], "OWNER_NAME"), ("DE parcels", SV["DE parcels"] + "/0", None)]:
    try:
        j = S.get(u + "/query", params={"where": "1=1", "outFields": "*", "resultRecordCount": 3, "f": "json"}, timeout=60).json()
        for ft in j.get("features", [])[:3]:
            a = ft["attributes"]
            o = {x: ("<filled>" if a[x] not in (None, "", " ") else "<empty>") + ("" if not isinstance(a[x], str) or not re.search(r"redact", a[x] or "", re.I) else " REDACTED") for x in a if re.search(r"own", x, re.I)}
            print("   SAMPLE", k, o)
    except Exception as e:
        print("   SAMPLE", k, "EXC", str(e)[:120])
