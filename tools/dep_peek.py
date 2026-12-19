"""Probe (read-only): daily check."""
import os, sys, re, requests
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
one = lambda s: c.execute(s).fetchone()
print("T plans", one("select count(*), count(distinct project_id) from plan_links"))
print("T plan_docs", one("select count(*), count(*) filter (where sheets>0) from plan_docs"))
for r in c.execute("""select pl.project_id, p.name, p.municipality, pl.document_id, pl.page, pl.label, pl.how, ps.created_at::date,
       left(regexp_replace(coalesce(ps.text,''),'\\s+',' ','g'),200)
  from plan_links pl join plan_sheets ps using (document_id, page) join pipeline p on p.id::text = pl.project_id
 where ps.created_at >= now() - interval '2 days' order by ps.created_at desc limit 40""").fetchall():
    print("NEW", r)
UA = "ZoningTrack (zoningtrack.com)"
pages = ["https://www.fountainhill.org/government/council-minutes/", "https://www.fountainhill.org/government/planning-zoning/",
 "https://penargylborough.com/forms-documents/agendas-minutes/", "https://www.cityofarnoldpa.org/agenda-and-meeting-minutes",
 "https://bennertownship.org/planning-zoning/planning-commission/", "https://www.dicksoncityborough.org/en-US",
 "https://northheidelbergtwp.org/board-of-supervisors-meetings/", "https://northheidelbergtwp.org/planning-commission/"]
for u in pages:
    try:
        r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
        links = re.findall(r'href=["\']([^"\']+)', r.text)
        keep = [l for l in links if re.search(r'(pdf|document|agenda|minute|upload|DocumentCenter|planning)', l, re.I)]
        print("PAGE", u, r.status_code, len(r.text), "links", len(links))
        for l in keep[:40]: print("  L", l[:160])
    except Exception as e:
        print("PAGE", u, "ERR", e)
