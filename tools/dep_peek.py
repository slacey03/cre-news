import sys, requests, json, re
sys.path.insert(0, "tools")
from db import connect
c = connect()
cols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='pipeline'").fetchall()]
print("COLS", cols)
for r in c.execute("select * from pipeline where name ilike '%%imperial%%' or address ilike '%%imperial%%'").fetchall():
    d = dict(zip(cols, r)); print("PROJ", {k: (str(v)[:300] if v is not None else None) for k, v in d.items()})
print("NEWSPIN", c.execute("""select n.article_id, n.lat, n.lon, n.project_id, n.project_name from (select * from news_pins()) n where n.project_name ilike '%%imperial%%' or (n.lat between 40.578 and 40.590 and n.lon between -75.632 and -75.616)""").fetchall())
# source documents text around 'Imperial'
dcols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='documents'").fetchall()]
print("DCOLS", dcols)
for row in c.execute("select id, title, url from documents where id in (select document_id from projects where project_name ilike '%%imperial%%' or address ilike '%%imperial%%') limit 10").fetchall():
    print("DOC", row)
    t = c.execute("select text from document_text where document_id=%s", (row[0],)).fetchone()
    if t and t[0]:
        for m in re.finditer(r"(?i)imperial", t[0]):
            print("  CTX", t[0][max(0, m.start()-300): m.end()+300].replace("\n", " "))
            break
        for m in re.finditer(r"(?i)(pin|parcel)[^\n]{0,80}\d{6,}", t[0]):
            print("  PIN", m.group(0)[:150])
O = "https://services1.arcgis.com/XWDNR4PQlDQwrRCL/ArcGIS/rest/services/ATestParcel/FeatureServer/0/query"
q = requests.get(O, params={"f": "json", "where": "ADDRESS like '%IMPERIAL%' OR NAMOWN like '%JAINDL%' AND DIST='20'", "outFields": "PIN,ADDRESS,LAT,LONG,DEDDIM,NAMOWN,DTLUSE", "returnGeometry": "false"}, timeout=60).json()
for f in q.get("features", []): print("PARCEL", f["attributes"])
