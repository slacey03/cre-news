import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("NOW", c.execute("select count(distinct project_id), count(*) from plan_links").fetchone(), c.execute("select count(*) from plan_docs").fetchone())
print("ALL", c.execute("select count(*) from pipeline").fetchone())
print("CATS", c.execute("""select category, count(*), count(*) filter (where id::text in (select project_id from plan_links))
   from pipeline group by 1 order by 2 desc limit 14""").fetchall())
print("SITEDEV12", c.execute("""select count(*), count(*) filter (where id::text in (select project_id from plan_links)) from pipeline
   where last_seen >= current_date - 365 and (category ~* 'subdivision|land development|commercial|industrial|residential major|mixed|retail|office|warehouse'
   or stage ~* 'sketch|preliminary|final|land development|subdivision')""").fetchone())
