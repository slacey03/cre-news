"""Probe (read-only): aggregate stats and rounded project locations for a marketing graphic."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
cols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='projects'").fetchall()]
print("T cols", cols)
dc = next((x for x in ['first_seen','first_seen_at','created_at','latest_meeting','last_seen'] if x in cols), None)
print("T datecol", dc)
w = f"{dc} >= now() - interval '12 months'" if dc else "true"
print("T total", c.execute("select count(*) from projects").fetchone()[0])
print("T 12mo", c.execute(f"select count(*) from projects where {w}").fetchone()[0])
if dc: print("T 7d", c.execute(f"select count(*) from projects where {dc} >= now() - interval '7 days'").fetchone()[0])
if dc: print("T weekly avg 12w", c.execute(f"select round(count(*)/12.0) from projects where {dc} >= now() - interval '12 weeks'").fetchone()[0])
print("T counties", c.execute(f"select count(distinct x) from projects, unnest(string_to_array(county,'/')) x where {w}").fetchone()[0])
print("T munis", c.execute(f"select count(distinct municipality) from projects where {w}").fetchone()[0])
print("T docs12", c.execute("select count(*) from documents where meeting_date >= current_date - 365").fetchone()[0])
print("T munis_collecting", c.execute("select count(distinct municipality_key) from documents where meeting_date >= current_date - 365").fetchone()[0])
if 'category' in cols: print("T cats", c.execute(f"select category,count(*) from projects where {w} group by 1 order by 2 desc limit 12").fetchall())
pts = c.execute(f"select round(lat::numeric,2), round(lon::numeric,2), count(*) from projects where {w} and lat between 39.6 and 42.3 and lon between -80.6 and -74.6 group by 1,2").fetchall()
print("T npts", len(pts))
print("T PTS " + json.dumps([[float(a), float(b), n] for a, b, n in pts]))
