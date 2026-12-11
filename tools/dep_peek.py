import sys, json
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("RANGE", c.execute("select min(last_seen), max(last_seen), count(*) from pipeline").fetchone())
rows = c.execute("""select coalesce(county,'?'), count(*),
   count(*) filter (where municipality ilike '%township%' or municipality_key ~ 'twp|township'),
   count(*) filter (where id like 'news:%%')
   from pipeline where last_seen >= current_date - 365 group by 1 order by 2 desc""").fetchall()
print("OURS12", json.dumps(rows))
lv = c.execute("""select municipality, count(*) from pipeline where last_seen >= current_date - 365 and county in ('Lehigh','Chester') group by 1 order by 2 desc limit 40""").fetchall()
print("LVCH", json.dumps(lv))
print("TOT12", c.execute("select count(*), count(*) filter (where municipality ilike '%township%') from pipeline where last_seen >= current_date - 365").fetchone())
