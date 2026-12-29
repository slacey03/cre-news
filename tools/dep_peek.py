"""Probe (read only): towns with most recent projects lacking plans."""
import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = """select * from (select p.municipality_key, max(p.municipality) m, max(p.county) co, count(*) n, count(*) filter (where exists (select 1 from plan_links l where l.project_id = p.id::text)) wp
  from pipeline p where coalesce(p.category,'') <> 'residential' and p.last_seen::date >= current_date - 365 group by 1) t order by n - wp desc limit 45"""
for r in c.execute(q).fetchall(): print("TOWN", r)
