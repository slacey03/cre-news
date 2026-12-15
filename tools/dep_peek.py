"""Probe (read-only): retail newsletter data shape."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
q = lambda s, *a: c.execute(s, a).fetchall()
for r in q("select category, count(*) from pipeline where county in ('Lehigh','Northampton') and last_seen >= current_date-30 group by 1 order by 2 desc"):
    print("T CAT", r)
for r in q("""select name, municipality, category, use, stage, outcome, square_feet, acres, left(request,160), first_seen, last_seen, status
 from pipeline where county in ('Lehigh','Northampton') and last_seen >= current_date-10
 and (category ~* 'retail|restaurant|commercial|mixed' or use ~* 'retail|restaurant|store|gas|convenience|wawa|sheetz|car wash|bank|grocery|drive')
 order by last_seen desc limit 40"""):
    print("T P", json.dumps(r, default=str)[:420])
print("T COLS", [d[0] for d in c.execute("select * from pipeline limit 0").description])
for r in q("select data from news_articles order by published_ts desc limit 2"):
    print("T N", json.dumps(r[0])[:900])
for r in q("select count(*) from news_articles where published_ts > extract(epoch from now()-interval '7 days')"):
    print("T NWK", r)
