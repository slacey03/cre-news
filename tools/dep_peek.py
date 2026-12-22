"""Probe (read-only): confirm the date fix."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect(); q=lambda s: c.execute(s).fetchall()
print("T future_by_muni", q("select municipality, count(*), max(last_seen) from pipeline where last_seen > current_date group by 1 order by 2 desc limit 6"))
print("T reno", q("select name, first_seen, last_seen, right(request,40) from pipeline where name ilike '357 Reno%'"))
print("T top20", q("select municipality, count(*) from (select municipality from pipeline order by least(last_seen,current_date) desc nulls last, id limit 20) x group by 1 order by 2 desc"))
print("T teaser", q("select municipality, last_seen from pipeline_teaser limit 5"))
