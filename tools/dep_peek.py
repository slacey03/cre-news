"""Read-only: how projects end — outcome and stage values, and how long since last activity."""
import os, psycopg
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    print("TOTAL", c.execute("select count(*) from pipeline").fetchone()[0])
    for r in c.execute("select coalesce(outcome,'(none)'), count(*) from pipeline group by 1 order by 2 desc limit 25"): print("OUT", r[1], r[0][:80])
    for r in c.execute("select coalesce(stage,'(none)'), count(*) from pipeline group by 1 order by 2 desc limit 25"): print("STG", r[1], r[0][:80])
    for r in c.execute("""select case when last_seen > now() - interval '3 months' then 'a <3mo' when last_seen > now() - interval '6 months' then 'b 3-6mo'
                          when last_seen > now() - interval '12 months' then 'c 6-12mo' else 'd 12mo+' end, count(*) from pipeline group by 1 order by 1"""): print("AGE", r[1], r[0])
    for r in c.execute("select municipality, name, outcome, stage from pipeline where (outcome || ' ' || stage) ~* 'denied|withdrawn|rejected|expired|abandon|tabled' order by last_seen desc limit 12"):
        print("   ", r[0], "|", (r[1] or "")[:50], "|", r[2], "|", r[3])
