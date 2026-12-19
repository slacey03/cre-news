"""Probe (read-only): are plan links orphaned by a project rebuild?"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
print("T links", c.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
print("T orphan", c.execute("select count(*) from plan_links pl where not exists (select 1 from pipeline p where p.id::text = pl.project_id::text)").fetchone())
print("T LV linked", c.execute("""select p.county, count(distinct p.id) from plan_links pl join pipeline p on p.id::text = pl.project_id::text
   where p.county in ('Lehigh','Northampton') group by 1""").fetchall())
print("T sheets by LV doc linked?", c.execute("""select count(*) filter (where exists (select 1 from plan_links pl where pl.document_id=s.document_id and pl.page=s.page)), count(*)
   from plan_sheets s join documents d on d.id=s.document_id join municipalities m on m.key=d.municipality_key where m.county in ('Lehigh','Northampton')""").fetchone())
print("T LV links by county of project", c.execute("""select p.county, p.municipality, count(*) from plan_links pl join plan_sheets s using (document_id, page)
   join documents d on d.id=s.document_id join municipalities m on m.key=d.municipality_key join pipeline p on p.id::text=pl.project_id::text
   where m.county in ('Lehigh','Northampton') group by 1,2 order by 3 desc limit 10""").fetchall())
print("T pipeline Bethlehem county", c.execute("select county, count(*) from pipeline where municipality ilike 'city of bethlehem%' or municipality ilike 'bethlehem city%' group by 1").fetchall())
