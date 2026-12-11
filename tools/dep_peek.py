import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("N", c.execute("select count(distinct project_id), count(*) from plan_links").fetchone(),
      c.execute("select count(*) from plan_docs").fetchone(), c.execute("select count(*) from plan_sheets").fetchone())
print("BYCOUNTY", c.execute("""select m.county, count(distinct l.project_id) from plan_links l join pipeline p on p.id::text = l.project_id
   join municipalities m on m.key = p.municipality_key group by 1 order by 2 desc limit 12""").fetchall())
