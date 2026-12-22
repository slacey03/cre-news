"""Probe (read-only): plan coverage, backlog, newest links for spot check."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect(); q=lambda s, *a: c.execute(s, a).fetchone()
print("T links", q("select count(*), count(distinct project_id), count(distinct document_id) from plan_links"))
print("T links_before_24h", q("select count(distinct project_id) from plan_links l where exists (select 1 from plan_sheets s where s.document_id=l.document_id and s.page=l.page and s.created_at < now()-interval '20 hours')"))
print("T sheets", q("select count(*), count(*) filter (where created_at > now()-interval '24 hours') from plan_sheets"))
print("T docs", c.execute("select status, count(*) from plan_docs group by 1 order by 2 desc").fetchall())
print("T backlog", q("""select count(*) from documents d
 where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.meta->>'plan_post' = 'true' or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)') and coalesce(d.kind, '') <> 'minutes'
   and d.url like 'http%%'
   and not exists (select 1 from plan_docs x where x.document_id = d.id and coalesce(x.detector, 1) >= 2 and coalesce(x.note, '') <> '>120 MB'
                     and not (x.sheets = 30 and x.note ~ '^(3[1-9]|[4-9][0-9]|[0-9]{3,}) '))"""))
for r in c.execute("""select l.project_id, l.document_id, l.page, round(l.score::numeric,2), l.label, l.how, s.w, s.h, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),220), s.created_at
   from plan_links l join plan_sheets s on s.document_id=l.document_id and s.page=l.page
  order by s.created_at desc limit 40""").fetchall():
    print("S", r)
