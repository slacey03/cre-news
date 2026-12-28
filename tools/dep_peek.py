"""Probe (read only): towns with most recent projects lacking plans."""
import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
pc = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='pipeline'").fetchall()]
print("PIPECOLS", pc)
q = """select * from (select p.municipality_key, max(p.municipality) m, count(*) n, count(*) filter (where exists (select 1 from plan_links l where l.project_id = p.id::text)) wp
  from pipeline p where coalesce(p.category,'') <> 'residential' and p.last_seen::date >= current_date - 365 group by 1) t order by n - wp desc limit 40"""
try:
    for r in c.execute(q).fetchall(): print("TOWN", r)
except Exception as e: print("ERR", e)
