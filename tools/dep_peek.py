"""Probe: plan yield by source (read only)."""
import os, psycopg
conn = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: conn.execute(s, a).fetchall()
for r in q("""select split_part(d.id,'/',1) src, count(*) docs, count(x.document_id) checked, coalesce(sum(x.sheets),0) sheets,
     (select count(distinct pl.project_id) from plan_links pl where split_part(pl.document_id,'/',1)=split_part(d.id,'/',1)) projs
   from documents d left join plan_docs x on x.document_id=d.id
   where split_part(d.id,'/',1) ~ '^(lvpc|bcpc|cumberland|lancaster|lcpc|adams|chester|ccpc|york|ycpc|dauphin|tcrpc|montco|mcpc|delco|berks)' group by 1 order by 1"""): print("SRC", r)
for r in q("""select d.id, d.url, d.pages, d.meeting_date, x.status, x.sheets, x.note from documents d left join plan_docs x on x.document_id=d.id
   where d.id like 'lvpc/%%' order by d.meeting_date desc limit 12"""): print("LV", r)
print("TOP", q("""select split_part(document_id,'/',1), count(distinct project_id) from plan_links group by 1 order by 2 desc limit 25"""))
print("PLANSRC", q("""select split_part(document_id,'/',1), count(distinct project_id) from plan_links where split_part(document_id,'/',1) like '%%-plans' group by 1 order by 2 desc"""))
print("LEFT", q("""select split_part(d.id,'/',1), count(*) from documents d where d.meeting_date >= current_date - 730 and coalesce(d.kind,'')<>'minutes' and d.url like 'http%%'
   and not exists (select 1 from plan_docs x where x.document_id=d.id) and (d.pages >= 3 or d.meta->>'plan_post'='true') group by 1 order by 2 desc limit 15"""))
