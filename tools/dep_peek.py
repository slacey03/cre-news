"""Probe: AI cost per document (for state cost estimates) + NY/VA GIS reachability."""
import os, sys, requests
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
dcols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='documents'").fetchall()]
bcols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='extract_batches'").fetchall()]
print("DCOLS", dcols); print("BCOLS", bcols)
print("COST30", c.execute("select coalesce(sum(cost),0), count(*) from extract_batches where coalesce(finished_at, submitted_at) > now() - interval '30 days'").fetchone())
for col in ("created_at", "collected_at", "loaded_at"):
    if col in dcols:
        print("DOCS30", col, c.execute(f"select count(*) from documents where {col} > now() - interval '30 days'").fetchone())
print("DOCS12MO_PA", c.execute("select count(*) from documents where meeting_date >= current_date - 365").fetchone())
print("TOWNS12MO_PA", c.execute("select count(distinct municipality_key) from documents where meeting_date >= current_date - 365").fetchone())
for u in ["https://gisservices.its.ny.gov/arcgis/rest/services/NYS_Tax_Parcels_Public/MapServer?f=json",
          "https://vginmaps.vdem.virginia.gov/arcgis/rest/services?f=json",
          "https://gismaps.vdem.virginia.gov/arcgis/rest/services?f=json"]:
    try:
        r = requests.get(u, timeout=30, headers={"User-Agent": "ZoningTrack (zoningtrack.com)"}); print("GIS", u, r.status_code, len(r.text), r.text[:120].replace("\n", " "))
    except Exception as e:
        print("GIS", u, "ERR", str(e)[:150])
