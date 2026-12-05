import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("NEWSONLY", c.execute("""select count(*), count(*) filter (where address ~ '\\d'), count(*) filter (where lat is not null)
  from pipeline where boards <@ (select array_agg(distinct 'News: '||coalesce(outlet,'')) from news_mentions)""").fetchone())
print("WITHNEWS", c.execute("select count(*) from pipeline where exists (select 1 from unnest(boards) b where b like 'News: %%') and not boards <@ (select array_agg(distinct 'News: '||coalesce(outlet,'')) from news_mentions)").fetchone())
for r in c.execute("select municipality, name, address, status from pipeline where name ilike '%%convenience%%' and municipality ilike '%%macungie%%' limit 3"): print("EX", r)
