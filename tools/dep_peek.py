"""Probe: gap-county counts now (12 months, same rule as the Boardwalk comparison) and plan coverage. Read-only."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
them = {"Allegheny": 2617, "Bucks": 941, "Westmoreland": 921, "Luzerne": 844, "Lackawanna": 559, "Clarion": 524, "Beaver": 473,
        "Schuylkill": 438, "Carbon": 372, "Cambria": 301, "Bradford": 296, "Indiana": 153, "Susquehanna": 135, "Sullivan": 133, "Adams": 0}
ours = dict(c.execute("select county, count(*) from pipeline where last_seen >= current_date - 365 and category not in ('residential minor','property maintenance') group by 1").fetchall())
for k, v in them.items(): print(f"T {k:13s} us {ours.get(k, 0):>5} | them {v:>5}")
print("T statewide us:", sum(ours.values()))
print("T projects with plans:", c.execute("select count(distinct project_id) from plan_links").fetchone()[0],
      "| plan sheets:", c.execute("select count(*) from plan_sheets").fetchone()[0])
