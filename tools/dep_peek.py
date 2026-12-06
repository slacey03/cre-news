import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("ST", c.execute("select status, count(*) from pipeline group by 1 order by 2 desc").fetchall())
for r in c.execute("select municipality, name, address, last_seen from pipeline where status='completed' order by last_seen desc limit 4"): print("DONE", r)
print("PINCOLS", [d[0] for d in c.execute("select * from pg_proc where proname='news_pins'").description][:3], c.execute("select pg_get_function_result('public.news_pins'::regproc)").fetchone())
