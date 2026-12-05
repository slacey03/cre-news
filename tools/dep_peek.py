import requests, time, os, psycopg
URL="https://jrlircehkzivwkcauzdt.supabase.co/rest/v1/"; K="sb_publishable_BwmJpTu23Omlk5F8ZfXW7A__UnnnEyX"
for q in ["pipeline_stats?select=*", "news_teaser?select=title"]:
    t=time.time(); r=requests.get(URL+q, headers={"apikey":K}); print("Q", q, r.status_code, round(time.time()-t,2), r.text[:500])
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("ART", c.execute("select count(*) from news_articles").fetchone())
print("PINS", c.execute("""select count(distinct substr(t->>'document_id',6)) from pipeline p, jsonb_array_elements(p.timeline) t where p.lat is not null and t->>'document_id' like 'news:%%'""").fetchone())
