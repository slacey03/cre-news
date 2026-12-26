"""Probe: plan coverage + spot check."""
import os, psycopg, re
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: c.execute(s, a).fetchall()
print("LINKS", q("select count(*), count(distinct project_id) from plan_links"))
print("SHEETS", q("select count(*), count(distinct document_id) from plan_sheets"))
print("DOCS", q("select count(*) from plan_docs"))
print("LINKHOW", q("select how, count(*), count(distinct project_id) from plan_links group by how order by 2 desc"))
rows = q("""select s.document_id, s.page, s.score, s.label, round(s.w), round(s.h), left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),160), s.created_at::date,
   (select count(*) from plan_links l where l.document_id=s.document_id and l.page=s.page)
   from plan_sheets s where s.created_at > now() - interval '30 hours' and exists (select 1 from plan_links l where l.document_id=s.document_id and l.page=s.page)
   order by s.score asc limit 40""")
for r in rows:
    t = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", r[6])
    print("S", r[0][-45:], r[1], r[2], r[3], r[4], r[5], "|", t)
