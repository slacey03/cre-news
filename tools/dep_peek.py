import sys, requests, json
sys.path.insert(0, "tools")
from db import connect
c = connect()
for name, num in [("10th", "400"), ("12th", "1123"), ("5th", "100"), ("3rd", "601"), ("reading", "25"), ("chestnut", "8053"), ("warwick", "434"), ("penn", "3582"), ("easton", "4457")]:
    print("PTS", name, num, c.execute("select county, muni, num, dir, name, suf, round(lat::numeric,5), round(lon::numeric,5) from address_points where name = %s and num = %s", (name, num)).fetchall()[:6])
print("NAMES10", c.execute("select name, count(*) from address_points where county='berks' and (name like '%%10%%' or name like '%%tenth%%') group by 1 order by 2 desc limit 10").fetchall())
B = "https://services.pasda.psu.edu/server/rest/services/pasda/BerksCounty/MapServer/0/query"
r = requests.get(B, params={"f": "json", "where": "MUNI='READING' AND BLDG_NUM='400'", "outFields": "BLDG_NUM,ST_PREFIX,ST_PRETYPE,ST_NAME,ST_TYPE,MSAG_ADD", "returnGeometry": "false", "resultRecordCount": 12}, timeout=60).json()
print("RAW", [f["attributes"] for f in r.get("features", [])])
print("NOPARSE", c.execute("select count(*) from address_points where county='berks'").fetchone())
