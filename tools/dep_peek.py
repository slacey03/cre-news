import requests, json, collections
def j(u, **p):
    try:
        r = requests.get(u, params={"f": "json", **p}, timeout=90)
        try: return r.json()
        except Exception: return {"HTTP": r.status_code, "TXT": r.text[:150]}
    except Exception as e: return {"ERR": str(e)[:200]}
print("NROBOTS", requests.get("https://gis.northamptoncounty.org/robots.txt", timeout=30).text[:300].replace("\n"," | "))
N = "https://gis.northamptoncounty.org/arcgisweb/rest/services/Assessment_Services/Land_Records_LGM/MapServer/6"
m = j(N); print("NFIELDS", [f["name"] for f in m.get("fields", [])] if "fields" in m else m, m.get("maxRecordCount"))
print("NCOUNT", j(N + "/query", where="1=1", returnCountOnly="true"))
q = j(N + "/query", where="1=1", outFields="*", resultRecordCount=2, outSR=4326); print("NSAMPLE", json.dumps(q.get("features", q))[:1500])
O = "https://services1.arcgis.com/XWDNR4PQlDQwrRCL/ArcGIS/rest/services/ATestParcel/FeatureServer/0"
q = j(O + "/query", where="ADDRESS like '7660 IMPERIAL%'", outFields="PIN,DIST,ADDRESS,LONUM,HINUM,LAT,LONG,DEDDIM,NAMOWN", returnGeometry="false"); print("LIMP", json.dumps(q.get("features", q)))
q = j(O + "/query", where="1=1", outStatistics=json.dumps([{"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"}]), groupByFieldsForStatistics="DIST"); print("LDIST", sorted((f["attributes"]["DIST"], f["attributes"]["n"]) for f in q.get("features", [])))
P = "https://services.pasda.psu.edu/server/rest/services/pasda/LehighCounty/MapServer/4"
q = j(P + "/query", where="1=1", outFields="*", returnGeometry="false"); print("LMUNI", [f["attributes"] for f in q.get("features", [])][:40])
