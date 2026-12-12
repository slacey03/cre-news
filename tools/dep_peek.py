"""Probe: staged-state GIS reachability; AI cost per document."""
import os, sys, requests
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
for u in ["https://gisservices.its.ny.gov/arcgis/rest/services/NYS_Tax_Parcels_Public/MapServer?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services?f=json",
          "https://gismaps.vita.virginia.gov/arcgis/rest/services?f=json"]:
    try:
        r = requests.get(u, timeout=40, headers={"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com)"}); print("GIS", r.status_code, len(r.text), u, r.text[:160].replace("\n", " "))
    except Exception as e: print("GIS FAIL", u, str(e)[:160])
conn = connect()
print(conn.execute("""select to_char(date_trunc('month', coalesce(finished_at, submitted_at)),'YYYY-MM'), count(*), round(sum(cost)::numeric,2)
                      from extract_batches where cost is not null group by 1 order by 1 desc limit 3""").fetchall())
print("docs read by month", conn.execute("select to_char(date_trunc('month', extracted_at),'YYYY-MM'), count(*) from documents where extracted_at is not null group by 1 order by 1 desc limit 3").fetchall())
