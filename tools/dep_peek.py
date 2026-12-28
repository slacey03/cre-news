"""Probe (read only): towns with most recent projects lacking plans."""
import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
pc = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='pipeline'").fetchall()]
print("PIPECOLS", pc)
q = """select p.municipality_key, count(*) n, count(*) filter (where exists (select 1 from plan_links l where l.project_id = p.id::text)) wp
  from pipeline p where p.last_date >= current_date - 365 group by 1 order by n - count(*) filter (where exists (select 1 from plan_links l where l.project_id = p.id::text)) desc limit 40"""
try:
    for r in c.execute(q).fetchall(): print("TOWN", r)
except Exception as e: print("ERR", e)
