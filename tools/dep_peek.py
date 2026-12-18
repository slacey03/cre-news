"""Probe (read-only): Lehigh/Northampton coverage by municipality."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for r in c.execute("""
  select m.key, m.name, m.county,
         count(d.id) filter (where d.meeting_date >= current_date - 365) docs12,
         max(d.meeting_date) last_meeting, max(d.collected_at)::date last_collected,
         string_agg(distinct d.board, '; ') filter (where d.meeting_date >= current_date - 365) boards
    from municipalities m left join documents d on d.municipality_key = m.key
   where m.county in ('Lehigh','Northampton')
   group by 1,2,3 order by 3,2""").fetchall():
    print("T M", "|".join(str(x) for x in r))
for r in c.execute("""select municipality, county, count(*) from pipeline where county in ('Lehigh','Northampton')
   and last_seen >= current_date - 365 group by 1,2 order by 2,1""").fetchall():
    print("T P", "|".join(str(x) for x in r))
