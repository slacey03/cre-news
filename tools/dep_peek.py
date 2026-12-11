import requests, json, time
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
B = "https://data.wprdc.org/api/3/action/"
r = S.get("https://data.wprdc.org/robots.txt", timeout=30); print("ROBOTS", r.status_code, r.text[:400].replace("\n", " | "))
for q in ["zoning", "permits pittsburgh", "planning commission", "development review"]:
    j = S.get(B + "package_search", params={"q": q, "rows": 12}, timeout=60).json()
    for p in j["result"]["results"]:
        res = [(x.get("name") or "")[:40] + " [" + (x.get("format") or "") + "] " + x["id"] + (" DS" if x.get("datastore_active") else "") for x in p["resources"]][:4]
        print("PKG", q, "|", p["name"], "|", p.get("organization", {}).get("title"), "|", p.get("metadata_modified", "")[:10], "|", res)
    time.sleep(2)
