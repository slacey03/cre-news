"""Probe: plan coverage by town."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
cols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='projects'").fetchall()]
print("PCOLS", cols)
mk = "municipality_key" if "municipality_key" in cols else None
rows = c.execute(f"""select p.{mk}, count(*) n, count(distinct l.project_id) withplans
  from projects p left join plan_links l on l.project_id = p.project_key::text
  group by 1 order by 2 desc limit 1""").fetchall() if False else []
