import requests, os, time, psycopg
URL="https://jrlircehkzivwkcauzdt.supabase.co/rest/v1/"; K="sb_publishable_BwmJpTu23Omlk5F8ZfXW7A__UnnnEyX"
for q in ["pipeline_stats?select=*", "news_teaser?select=title&limit=3", "news_articles?select=id&limit=1"]:
    t=time.time(); r=requests.get(URL+q, headers={"apikey":K}); print("Q", q, r.status_code, round(time.time()-t,2), r.text[:300])
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("DEF", c.execute("select pg_get_viewdef('public.pipeline_stats'::regclass)").fetchone()[0][:600])
