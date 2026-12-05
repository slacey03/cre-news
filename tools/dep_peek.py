import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("HOW", c.execute("select how, count(*) from news_reads group by 1 order by 2 desc").fetchall())
print("ADDR", c.execute("select count(*), count(address) from news_mentions").fetchone())
for r in c.execute("select name, address, municipality, county, developer, category, stage from news_mentions order by created_at desc limit 22"): print("PROJ", r)
