"""Probe (read-only): Bethlehem plans count; two-county labels; Allentown documents."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
print("T beth projects w/ plans", c.execute("""select count(distinct pl.project_id) from plan_links pl join pipeline p on p.id::text=pl.project_id::text where p.county='Northampton/Lehigh'""").fetchone())
print("T two-county labels", c.execute("select county, count(*) from pipeline where county like '%/%' group by 1 order by 2 desc").fetchall())
print("T allentown docs", c.execute("""select board, kind, count(*), count(*) filter (where pages is null), min(left(url,100)) from documents where municipality_key ilike 'allentown%' and meeting_date >= current_date-365 group by 1,2 order by 3 desc limit 8""").fetchall())
