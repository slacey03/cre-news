"""Probe (read-only): company-only prospect lists from project_parties (firms and owner companies), 24 months."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
cols=[r[0] for r in c.execute("select column_name from information_schema.columns where table_name='project_parties'").fetchall()]
print("T cols", cols)
eng = c.execute("""
  with f as (
    select trim(pp.data->'applicant_engineer'->>'firm') firm, p.county, p.municipality, p.id
    from project_parties pp join pipeline p on p.id = pp.pipeline_id
    where p.last_seen >= current_date - 730 and coalesce(pp.data->'applicant_engineer'->>'firm','') <> '')
  select firm, count(distinct id) n, count(distinct municipality) towns,
         string_agg(distinct county, ', ') counties
  from f group by firm order by n desc limit 40""").fetchall()
print("T ENG " + json.dumps([list(r) for r in eng]))
twp = c.execute("""
  with f as (
    select trim(pp.data->'township_engineer'->>'firm') firm, p.municipality, p.county
    from project_parties pp join pipeline p on p.id = pp.pipeline_id
    where p.last_seen >= current_date - 730 and coalesce(pp.data->'township_engineer'->>'firm','') <> '')
  select firm, count(distinct municipality) towns, string_agg(distinct county, ', ') counties
  from f group by firm order by towns desc limit 25""").fetchall()
print("T TWP " + json.dumps([list(r) for r in twp]))
own = c.execute("""
  with f as (
    select trim(pp.data->'owner'->>'name') owner, p.county, p.id
    from project_parties pp join pipeline p on p.id = pp.pipeline_id
    where p.last_seen >= current_date - 730 and coalesce((pp.data->'owner'->>'company')::boolean,false)
      and coalesce(pp.data->'owner'->>'name','') <> '')
  select owner, count(distinct id) n, string_agg(distinct county, ', ') counties
  from f group by owner having count(distinct id) >= 2 order by n desc limit 40""").fetchall()
print("T OWN " + json.dumps([list(r) for r in own]))
print("T totals", c.execute("select count(*), count(*) filter (where coalesce(data->'applicant_engineer'->>'firm','')<>''), count(*) filter (where coalesce((data->'owner'->>'company')::boolean,false)) from project_parties").fetchone())
