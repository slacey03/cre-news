"""Probe: test Centre Twp collector; inspect one low-score plan link."""
import os, sys, subprocess, re
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for r in c.execute("""select l.project_id, l.document_id, l.page, l.score, l.label, l.how, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),400), p.name
                      from plan_links l join plan_sheets s using (document_id, page) left join projects p on p.id = l.project_id
                      where l.score < 0 order by l.score limit 40""").fetchall():
    print("NEG", r)
print("NEGCOUNT", c.execute("select count(*), count(distinct project_id) from plan_links where score < 0").fetchall())
print("SCOREDIST", c.execute("select round(score), count(*) from plan_links group by 1 order by 1").fetchall())
r = subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "centre-berks"], capture_output=True, text=True, timeout=1500)
print(r.stdout[-4000:]); print(r.stderr[-2000:])
