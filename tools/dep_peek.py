"""Probe (read-only): aggregate stats and rounded project locations for a marketing graphic."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
q = lambda s: c.execute(s).fetchone()[0]
w = "last_seen >= current_date - 365"
print("T pipeline_all", q("select count(*) from pipeline"))
print("T active12", q(f"select count(*) from pipeline where {w}"))
print("T new12", q("select count(*) from pipeline where first_seen >= current_date - 365"))
print("T new_wk_avg_12w", q("select round(count(*)/12.0) from pipeline where first_seen >= current_date - 84 and first_seen <= current_date"))
print("T counties12", q(f"select count(distinct trim(x)) from pipeline, unnest(string_to_array(county,'/')) x where {w}"))
print("T munis12", q(f"select count(distinct municipality_key) from pipeline where {w}"))
print("T munis_collecting", q("select count(distinct municipality_key) from documents where meeting_date >= current_date - 365"))
print("T docs12", q("select count(*) from documents where meeting_date >= current_date - 365"))
print("T cats", c.execute(f"select category,count(*) from pipeline where {w} group by 1 order by 2 desc limit 12").fetchall())
print("T located", q(f"select count(*) from pipeline where {w} and lat is not null"))
pts = c.execute(f"select round(lat::numeric,2), round(lon::numeric,2), count(*) from pipeline where {w} and lat between 39.6 and 42.3 and lon between -80.6 and -74.6 group by 1,2").fetchall()
print("T npts", len(pts))
print("T PTS " + json.dumps([[float(a), float(b), n] for a, b, n in pts]))
