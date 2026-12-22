"""Probe (read-only): future-dated projects and Philadelphia share of the default list."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
q=lambda s: c.execute(s).fetchall()
print("T future_by_muni", q("select municipality, count(*), min(first_seen), max(last_seen) from pipeline where last_seen > current_date or first_seen > current_date group by 1 order by 2 desc limit 10"))
print("T future_total", q("select count(*) filter (where first_seen > current_date), count(*) filter (where last_seen > current_date) from pipeline"))
print("T sample", q("select id, name, first_seen, last_seen, stage from pipeline where municipality ilike 'city of philadelphia' and last_seen > current_date order by last_seen desc limit 5"))
print("T doc_dates", q("select d.meeting_date, d.kind, d.board, left(d.url,90) from documents d where d.municipality_key ilike '%philadelphia%' and d.meeting_date > current_date order by d.meeting_date desc limit 5"))
print("T top50_last30", q("select municipality, count(*) from (select municipality from pipeline where last_seen <= current_date order by last_seen desc limit 50) x group by 1 order by 2 desc limit 8"))
print("T share_30d", q("select round(100.0*count(*) filter (where municipality ilike 'city of philadelphia')/count(*),1), count(*) from pipeline where last_seen >= current_date-30 and last_seen <= current_date"))
print("T philly_cats_30d", q("select category, count(*) from pipeline where municipality ilike 'city of philadelphia' and last_seen >= current_date-30 group by 1 order by 2 desc"))
