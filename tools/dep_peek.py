"""Probe (read-only): sketch-plan coverage in Lehigh and Northampton."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
q = lambda s: c.execute(s).fetchall()
print("T STATE", q("""select count(distinct pl.project_id) from plan_links pl"""))
print("T LV", q("""select p.county, count(*) filter (where p.last_seen >= current_date-365) projects12,
     count(distinct pl.project_id) with_plans from pipeline p left join plan_links pl on pl.project_id = p.id
     where p.county in ('Lehigh','Northampton') group by 1"""))
for r in q("""select m.name, m.county, count(d.id) docs, count(d.id) filter (where coalesce(d.kind,'')<>'minutes') nonmin,
      round(avg(d.pages) filter (where coalesce(d.kind,'')<>'minutes')) avgpages,
      max(d.pages) maxpages, count(pd.document_id) checked, coalesce(sum(pd.sheets),0) sheets,
      count(pd.document_id) filter (where pd.status <> 'ok') notok, string_agg(distinct pd.status, ',') statuses
    from municipalities m join documents d on d.municipality_key = m.key
    left join plan_docs pd on pd.document_id = d.id
   where m.county in ('Lehigh','Northampton') and d.meeting_date >= current_date - 730
   group by 1,2 order by sheets desc, docs desc"""):
    print("T M", "|".join(str(x) for x in r))
for r in q("""select d.municipality_key, d.board, d.kind, d.pages, pd.status, pd.sheets, left(d.url,110) from documents d
   left join plan_docs pd on pd.document_id = d.id join municipalities m on m.key=d.municipality_key
   where m.county in ('Lehigh','Northampton') and d.pages >= 40 and d.meeting_date >= current_date - 365 order by d.pages desc limit 25"""):
    print("T BIG", "|".join(str(x) for x in r))
