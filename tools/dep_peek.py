import requests, json, time
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
B = "https://data.wprdc.org/api/3/action/"
def sql(q):
    j = S.get(B + "datastore_search_sql", params={"sql": q}, timeout=120).json()
    if not j.get("success"): return {"err": j.get("error")}
    return j["result"]
P1 = "f4d1177a-f597-4c32-8cbf-7885f56253f6"; A1 = "f3b9a9aa-65e6-4943-8064-f7b63d33afad"
for rid in (P1, A1):
    j = S.get(B + "datastore_search", params={"resource_id": rid, "limit": 2}, timeout=60).json()["result"]
    print("FIELDS", rid[:8], [f["id"] for f in j["fields"]], "total", j.get("total"))
    for rec in j["records"]: print("   REC", {k: str(v)[:70] for k, v in rec.items()})
    time.sleep(2)
r = sql(f'select permit_type, count(*) from "{P1}" where issue_date >= \'2025-12-01\' group by 1 order by 2 desc limit 25')
print("PTYPES", r.get("records", r) if isinstance(r, dict) else r)
time.sleep(2)
r = sql(f'select work_type, count(*) from "{P1}" where issue_date >= \'2025-12-01\' group by 1 order by 2 desc limit 25')
print("WTYPES", r.get("records", r) if isinstance(r, dict) else r)
