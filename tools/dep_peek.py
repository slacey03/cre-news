"""Probe: how much CRE news does NewsTracker find in each part of PA? (counts only)"""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
conn = connect()
print("T keys:", conn.execute("select data from news_articles order by published_ts desc limit 1").fetchone()[0].keys())
tot = conn.execute("select count(*), min(published_ts), max(published_ts) from news_articles").fetchone(); print("T total:", tot)
for r in conn.execute("""select coalesce(reg, '(none)'), count(*) filter (where published_ts > extract(epoch from now() - interval '30 days')), count(*) filter (where published_ts > extract(epoch from now() - interval '90 days'))
     from news_articles, lateral (select jsonb_array_elements_text(case when jsonb_typeof(data->'regions')='array' then data->'regions' else '[]' end) reg) x
     group by 1 order by 3 desc"""): print("T region:", r)
for r in conn.execute("""select c, count(*) filter (where published_ts > extract(epoch from now() - interval '90 days')) n90
     from news_articles, lateral (select jsonb_array_elements_text(case when jsonb_typeof(data->'counties')='array' then data->'counties' else '[]' end) c) x
     group by 1 order by 2 desc"""): print("T county:", r)
print("T no county 90d:", conn.execute("""select count(*) from news_articles where published_ts > extract(epoch from now() - interval '90 days')
     and (data->'counties' is null or jsonb_typeof(data->'counties') <> 'array' or jsonb_array_length(data->'counties') = 0)""").fetchone())
for r in conn.execute("""select data->>'source', count(*) from news_articles where published_ts > extract(epoch from now() - interval '90 days') group by 1 order by 2 desc limit 40"""): print("T source:", r)
