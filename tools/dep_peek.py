"""Probe (read-only): 24-month marketing stats and county counts."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
q = lambda s: c.execute(s).fetchone()[0]
w = "last_seen >= current_date - 730"
print("T all", q("select count(*) from pipeline"))
print("T oldest_first_seen", q("select min(first_seen) from pipeline"))
print("T active24", q(f"select count(*) from pipeline where {w}"))
print("T munis24", q(f"select count(distinct municipality_key) from pipeline where {w}"))
print("T sources24", q("select count(distinct municipality_key) from documents where meeting_date >= current_date - 730"))
print("T docs24", q("select count(*) from documents where meeting_date >= current_date - 730"))
print("T new_wk_avg_12w", q("select round(count(*)/12.0) from pipeline where first_seen >= current_date - 84 and first_seen <= current_date"))
rows = c.execute(f"select trim(x), count(*) from pipeline, unnest(string_to_array(county,'/')) x where {w} group by 1").fetchall()
print("T CTY " + json.dumps(rows))
