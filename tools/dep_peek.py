"""Probe: what's available for a statewide pulse? (read-only, aggregates only)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
conn = connect()
print("T cols:", [r[0]+":"+r[1] for r in conn.execute("select column_name, data_type from information_schema.columns where table_name='pipeline' order by ordinal_position")])
for r in conn.execute("select category, count(*), count(*) filter (where square_feet>0), round(sum(square_feet) filter (where square_feet>0 and square_feet<5e6)) from pipeline group by 1 order by 2 desc"): print("T cat:", r)
for r in conn.execute("select left(id,4), count(*) from pipeline group by 1 order by 2 desc limit 10"): print("T idprefix:", r)
for r in conn.execute("select date_trunc('month', first_seen)::date, count(*) from pipeline where first_seen >= '2024-10-01' group by 1 order by 1"): print("T month:", r)
for r in conn.execute("select size from pipeline where size ~* 'unit' limit 12"): print("T size:", r[0][:80])
print("T units-parsable:", conn.execute(r"select count(*), sum((regexp_match(size, '(\d[\d,]*)\s*(?:residential\s+|dwelling\s+|apartment\s+|housing\s+)?units?', 'i'))[1]::text::numeric) from pipeline where size ~* '\d\s*(residential |dwelling |apartment |housing )?units?'").fetchone() if False else "")
print("T market_pulse def:", conn.execute("select left(pg_get_viewdef('market_pulse'), 300)").fetchone()[0].replace("\n"," "))
print("T first_seen def in link_projects: see repo")
