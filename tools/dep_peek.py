"""Probe (read-only): Aldi near Kutztown in our data."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for r in c.execute("""select name, address, municipality, stage, first_seen, last_seen, jsonb_array_length(timeline) from pipeline
   where (name ilike '%aldi%' or request ilike '%aldi%') and county ilike '%berks%'""").fetchall(): print("T P", r)
for r in c.execute("""select municipality_key, board, kind, meeting_date, left(url,100) from documents
   where (municipality_key ilike 'kutztown%' or municipality_key ilike 'maxatawny%') order by meeting_date desc limit 12""").fetchall(): print("T D", r)
for r in c.execute("""select municipality_key, board, kind, meeting_date, left(url,100) from documents
   where body ilike '%aldi%' and (municipality_key ilike 'kutztown%' or municipality_key ilike 'maxatawny%' or municipality_key ilike 'berks%')""").fetchall(): print("T A", r)
print("T news", c.execute("select data->>'title', data->>'link' from news_articles where data->>'title' ilike '%aldi%' and (data->>'title' ilike '%kutztown%' or data->>'summary' ilike '%kutztown%')").fetchall())
