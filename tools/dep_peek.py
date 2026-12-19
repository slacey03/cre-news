"""Probe (read-only): today's numbers."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
one = lambda s: c.execute(s).fetchone()
print("T projects12", one("select count(*) from pipeline where last_seen >= current_date - 365"))
print("T new7", one("select count(*) from pipeline where first_seen >= current_date - 7"))
print("T plans", one("select count(distinct project_id) from plan_links"))
print("T LV plans", one("select count(distinct pl.project_id) from plan_links pl join pipeline p on p.id::text=pl.project_id::text where string_to_array(p.county,'/') && array['Lehigh','Northampton']"))
print("T parties", one("select count(*), count(*) filter (where data <> '{}'::jsonb), count(*) filter (where jsonb_array_length(related) > 0) from project_parties"))
print("T newtowns", c.execute("""select municipality_key, count(*) from documents where municipality_key in
 ('lynn','lower-milford','fountain-hill','bangor','hellertown','north-catasauqua','pen-argyl','walnutport','west-easton','williams','upper-mount-bethel','glendon','portland','stockertown')
 group by 1 order by 2 desc""").fetchall())
print("T newtown projects", one("""select count(*) from pipeline p where exists (select 1 from jsonb_array_elements(p.timeline) t, documents d where d.id = t->>'document_id' and d.municipality_key in
 ('lynn','lower-milford','fountain-hill','bangor','hellertown','north-catasauqua','pen-argyl','walnutport','west-easton','williams','upper-mount-bethel','glendon','portland','stockertown'))"""))
