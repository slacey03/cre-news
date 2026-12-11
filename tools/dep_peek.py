import os, psycopg
db = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: db.execute(s, a).fetchall()
print("TOTAL", q("select count(*), count(distinct project_id) from plan_links"))
print("DOCS", q("select status, count(*) from plan_docs group by 1 order by 2 desc limit 8"))
print("LEFT", q("""select count(*) from documents d where d.meeting_date >= current_date - 730 and d.pages >= 3
  and coalesce(d.kind,'') <> 'minutes' and d.url like 'http%%'
  and not exists (select 1 from plan_docs x where x.document_id=d.id and coalesce(x.detector,1) >= 2)"""))
print("NEW24h", q("select count(*), count(distinct project_id) from plan_links l join plan_sheets s using (document_id, page) where s.created_at > now() - interval '18 hours'"))
for r in q("""select l.project_id, l.document_id, l.page, round(s.w), round(s.h), l.label, l.how, s.score,
       left(regexp_replace(coalesce(s.text,''), '\\s+', ' ', 'g'), 220)
  from plan_links l join plan_sheets s using (document_id, page) order by s.created_at desc limit 40"""):
    print("S", r)
