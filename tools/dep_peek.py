import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("S", c.execute("""select m.county, p.name from pipeline p join municipalities m on m.key=p.municipality_key
  where p.name in ('Development near Stallings Road','Project Washington') or p.name like 'Dave''s Hot Chicken%%'""").fetchall())
print("TOT", c.execute("select count(*) from pipeline").fetchone())
