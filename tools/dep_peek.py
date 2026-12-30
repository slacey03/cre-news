"""Probe: plan coverage by source."""
import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
for r in c.execute("""with pl as (select split_part(document_id,'/',1) k, count(distinct project_id) n from plan_links group by 1)
  select split_part(d.id,'/',1) k, count(*) docs, count(x.document_id) checked, coalesce(sum(x.sheets),0) sheets, max(pl.n) projs
  from documents d left join pl on pl.k = split_part(d.id,'/',1) left join plan_docs x on x.document_id=d.id
  where split_part(d.id,'/',1) in ('lvpc','lancaster-county','adams-county','cumberland-county-reviews','bcpc','upper-uwchlan-chester','kennett-chester-plans','middle-smithfield-monroe-plans')
  group by 1 order by 1""").fetchall(): print("SRC", r)
for r in c.execute("""select split_part(document_id,'/',1), count(distinct project_id) from plan_links group by 1 order by 2 desc limit 15""").fetchall(): print("TOP", r)
for r in c.execute("""select x.status, x.note, count(*) from plan_docs x where x.document_id like 'lvpc/%%' or x.document_id like 'lancaster-county/%%' group by 1,2 order by 3 desc limit 10""").fetchall(): print("ST", r)
