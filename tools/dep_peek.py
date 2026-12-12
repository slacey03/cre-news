"""Probe: dry-run the watchlist job inside a transaction that is rolled back (nothing is kept, nothing is sent)."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
import notify as N, watch as W
conn = connect()
owner = conn.execute("""select u.id from auth.users u join members m on m.email_hash = encode(sha256(convert_to(lower(u.email),'UTF8')),'hex')
                        where m.note ilike '%(owner)%' limit 1""").fetchone()[0]
print("owner found:", bool(owner))
# a starred project with an upcoming date and plan sheets, and a project found recently with a pin
pid, name = conn.execute("""select p.id, p.name from pipeline p where exists (select 1 from plan_links l where l.project_id = p.id)
   and exists (select 1 from jsonb_array_elements(p.timeline) t where t->>'date' >= current_date::text) limit 1""").fetchone() or (None, None)
print("test project:", name)
conn.execute("insert into watch_stars (user_id, pipeline_id, name, created_at) values (%s, %s, %s, now() - interval '2 days')", (owner, pid, name))
conn.execute("insert into watch_state (pipeline_id, stage, status, mentions, next_date, plan_sheets, news) values (%s, 'x', 'active', 0, null, 0, 0) on conflict (pipeline_id) do update set mentions = 0, next_date = null, plan_sheets = 0, news = 0", (pid,))
lat, lon = conn.execute("select lat, lon from pipeline p join project_found f on f.id = p.id where lat is not null order by f.found_at desc limit 1").fetchone()
conn.execute("""insert into watch_areas (user_id, name, shape, created_at) values (%s, 'Probe circle', %s, now() - interval '30 days')""",
             (owner, json.dumps({"type": "circle", "center": [float(lat), float(lon)], "miles": 2})))
# record_changes commits; run its body without committing by swapping commit out
conn.commit = lambda: None
W.record_changes(conn)
for k, d in conn.execute("select kind, detail from watch_events where pipeline_id = %s order by id desc limit 5", (pid,)):
    print("event:", k, "|", d)
cols = W.CARD_COLS.replace(" ", "").split(",")
rows = {r[0]: dict(zip(cols, r)) for r in conn.execute(f"select {W.CARD_COLS} from pipeline").fetchall()}
got = W.build(conn, owner, rows, {"date", "decision", "plans", "news"})
if got:
    subj, body, eids, areas, intro = got
    print("subject:", subj); print("intro:", intro); print("star events:", len(eids), "area hits:", {k: len(v) for k, v in areas.items()})
    print("html size:", len(body))
else:
    print("nothing to send")
conn.rollback()
print("rolled back; watch_stars rows now:", conn.execute("select count(*) from watch_stars").fetchone()[0])
