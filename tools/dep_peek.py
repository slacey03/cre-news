"""Probe: spot-check OCR-based plan links (project name vs why)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
rows = c.execute("""select l.document_id, l.page, l.how, p.name, p.request is not null
  from plan_links l join plan_sheets s using (document_id, page) join pipeline p on p.id::text = l.project_id
 where s.ocr order by random() limit 40""").fetchall()
for r in rows: print("OCRLINK", r[0], r[1], "|", r[2], "|", (r[3] or "")[:70])
print("HOW", c.execute("""select case when how like 'address%%' or how like '%%parcel%%' then 'address/parcel' when how like '%%on sheet%%' then 'name on sheet' else 'name words' end, count(*), count(distinct project_id)
  from plan_links l join plan_sheets s using (document_id, page) where s.ocr group by 1""").fetchall())
