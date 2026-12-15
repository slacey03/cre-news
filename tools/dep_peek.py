"""Probe: timeline shape for LV retail projects."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for r in c.execute("""select name, timeline from pipeline where county in ('Lehigh','Northampton') and category in ('retail','restaurant')
  and last_seen >= current_date - 20 and stage ~* 'hearing|plan|review' limit 4""").fetchall():
    print("T", r[0], json.dumps(r[1], default=str)[:700])
print("T FUT", c.execute("""select count(*) from pipeline p, jsonb_array_elements(p.timeline) t where p.county in ('Lehigh','Northampton')
  and category in ('retail','restaurant') and (t->>'date') >= current_date::text""").fetchone())
