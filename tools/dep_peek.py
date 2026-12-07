import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("COUNTIES", c.execute("select count(distinct m.county) from pipeline p join municipalities m on m.key=p.municipality_key").fetchone())
print("MUNIS", c.execute("select count(*) from municipalities").fetchone(), c.execute("select count(distinct municipality_key) from pipeline").fetchone())
print("BYCOUNTY", c.execute("select m.county, count(*) from pipeline p join municipalities m on m.key=p.municipality_key group by 1 order by 2 desc").fetchall()[:80])
print("SRC", c.execute("select case when id like 'dep:%%' then 'dep' when id like 'news:%%' then 'news' else 'muni' end, count(*) from pipeline group by 1").fetchall())
print("STATS", c.execute("select * from site_stats").fetchall())
print("NEWS", c.execute("select count(*) from news_articles").fetchone())
