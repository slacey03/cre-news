import sys, json
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("PHLPIPE", c.execute("""select count(*), count(*) filter (where last_seen >= current_date - 365), count(lat), count(*) filter (where category='residential minor'),
  count(*) filter (where status='approved') from pipeline where county='Philadelphia'""").fetchone())
print("PHLCAT", c.execute("select category, count(*) from pipeline where county='Philadelphia' and last_seen >= current_date - 365 group by 1 order by 2 desc limit 12").fetchall())
for r in c.execute("""select name, category, status, left(request, 140), mentions from pipeline where county='Philadelphia' and coalesce(category,'') <> 'residential minor'
   and last_seen >= current_date - 120 order by random() limit 8""").fetchall(): print("SAMPLE", r)
