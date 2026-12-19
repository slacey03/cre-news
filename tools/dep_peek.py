"""Probe (read-only): 20 recent Lehigh Valley commercial projects without plans, for a by-hand source audit."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for r in c.execute("""
  select distinct on (p.municipality) p.name, p.address, p.municipality, p.county, p.category, p.stage, p.last_seen
    from pipeline p
   where string_to_array(p.county, '/') && array['Lehigh','Northampton']
     and p.category in ('retail','restaurant','industrial/warehouse','mixed-use','office','medical','hotel/hospitality','multifamily')
     and p.stage ~* 'plan|approv|sketch|preliminary|final|land dev'
     and p.last_seen >= current_date - 150 and p.address is not null
     and not exists (select 1 from plan_links pl where pl.project_id::text = p.id::text)
   order by p.municipality, coalesce(p.square_feet,0) desc, p.last_seen desc""").fetchall()[:24]:
    print("T", " | ".join(str(x) for x in r))
