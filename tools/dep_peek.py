"""Probe (read-only): Who's behind it coverage and backfill progress."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect(); q=lambda s: c.execute(s).fetchone()
print("T pipeline_24mo", q("select count(*) from pipeline where last_seen >= current_date-730"))
print("T checked", q("""select count(*), count(*) filter (where coalesce(data->'applicant'->>'name','')<>''),
   count(*) filter (where coalesce(data->'owner'->>'name','')<>''),
   count(*) filter (where coalesce(data->'applicant_engineer'->>'firm','')<>''),
   count(*) filter (where coalesce(data->'township_engineer'->>'firm','')<>''),
   count(*) filter (where coalesce(data->'attorney'->>'firm', data->'attorney'->>'person','')<>'') from project_parties"""))
print("T not_checked_24mo", q("select count(*) from pipeline p where last_seen >= current_date-730 and not exists (select 1 from project_parties pp where pp.pipeline_id=p.id)"))
print("T not_checked_nonphl", q("select count(*) from pipeline p where last_seen >= current_date-730 and municipality not ilike 'city of philadelphia' and not exists (select 1 from project_parties pp where pp.pipeline_id=p.id)"))
print("T batches", c.execute("select status, count(*), sum(jsonb_array_length(items)), round(sum(cost),2) from parties_batches group by 1").fetchall())
print("T pipeline_applicant", q("select count(*) filter (where coalesce(applicant,'')<>''), count(*) filter (where coalesce(owner,'')<>'') from pipeline where last_seen >= current_date-730"))
