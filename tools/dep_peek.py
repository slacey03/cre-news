import requests, json, sys, os
sys.path.insert(0, "tools")
from db import connect
def stats(u, f):
    r = requests.get(u + "/query", params={"f": "json", "where": "1=1", "outStatistics": json.dumps([{"statisticType": "count", "onStatisticField": "OBJECTID", "outStatisticFieldName": "n"}]), "groupByFieldsForStatistics": f}, timeout=120).json()
    return sorted((tuple(x["attributes"].get(k) for k in f.split(",")), x["attributes"]["n"]) for x in r.get("features", [])) or r
N = "https://gis.northamptoncounty.org/arcgisweb/rest/services/Assessment_Services/Land_Records_LGM/MapServer/6"
print("NMUNI", stats(N, "Muni,Municipality"))
m = requests.get(N, params={"f": "json"}, timeout=60).json(); print("NADV", m.get("advancedQueryCapabilities"))
B = "https://services.pasda.psu.edu/server/rest/services/pasda/BerksCounty/MapServer/0"
print("BMUNI", stats(B, "MUNI"))
m = requests.get(B, params={"f": "json"}, timeout=60).json(); print("BADV", m.get("advancedQueryCapabilities"))
c = connect()
print("PMUNI", c.execute("""select m.county, m.key, m.name, count(p.id), count(p.address) from municipalities m left join pipeline p on p.municipality_key = m.key
   where lower(m.county) similar to '%(lehigh|northampton|berks)%' group by 1,2,3 order by 1,2""").fetchall())
print("PCOUNTS", c.execute("""select lower(m.county), count(p.id), count(p.address), count(p.lat) from pipeline p join municipalities m on m.key = p.municipality_key group by 1 order by 2 desc limit 12""").fetchall())
