import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("HOW", c.execute("select how, count(*) from news_reads group by 1 order by 2 desc").fetchall())
for r in c.execute("select outlet, left(url,70), how from news_reads limit 20"): print("READ", r)
for r in c.execute("select name, address, municipality, county, category, stage from news_mentions limit 18"): print("PROJ", r)
