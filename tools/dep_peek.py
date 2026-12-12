"""Probe: spot-check newest plan links."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
conn = connect()
print("COVERAGE", conn.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
rows = conn.execute("""select l.document_id, count(*), min(l.score), max(l.score), string_agg(distinct coalesce(l.label,'-'), ', '), max(d.title)
   from plan_links l join plan_sheets s using (document_id, page) left join documents d on d.id = l.document_id
   where s.created_at > now() - interval '3 hours' group by 1 order by 2 desc limit 60""").fetchall()
for r in rows: print(" ", r[0][:60], r[1], r[2], r[3], r[4][:80], (r[5] or "")[:60])
print("new docs linked", len(rows))
