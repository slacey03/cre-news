"""Probe (read-only): towns collecting governing-body documents but no planning/zoning documents (24 months)."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
rows = c.execute("""
  select m.county, m.name, m.key,
         count(*) filter (where d.board !~* 'planning|zoning|zhb') gov,
         count(*) filter (where d.board ~* 'planning') pc,
         count(*) filter (where d.board ~* 'zoning|zhb') zhb
    from municipalities m join documents d on d.municipality_key = m.key
   where d.meeting_date >= current_date - 730 and m.key not like '%-county' and m.key not in ('lvpc','bcpc')
   group by 1,2,3 having count(*) filter (where d.board ~* 'planning') = 0 and count(*) filter (where d.board !~* 'planning|zoning|zhb') >= 6
   order by 1,2""").fetchall()
print("T total", len(rows))
from collections import Counter
print("T by county", Counter(r[0] for r in rows).most_common(40))
for r in rows: print("T", "|".join(str(x) for x in r))
