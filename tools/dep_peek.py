"""Probe: plan coverage numbers + recent plan links spot-check + North Braddock host check (read only)."""
import os, re, sys
sys.path.insert(0, "collectors")
import psycopg, requests

conn = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: conn.execute(s, a).fetchall()
print("LINKS", q("select count(*), count(distinct project_id), count(distinct document_id) from plan_links"))
print("SHEETS", q("select count(*), count(distinct document_id) from plan_sheets"))
print("DOCS by status", q("select status, count(*) from plan_docs group by 1 order by 2 desc"))
print("DOCS checked last 24h", q("select count(*) from plan_docs where checked_at > now() - interval '24 hours'"))
print("LEFT", q("""select count(*) from documents d
 where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)') and coalesce(d.kind, '') <> 'minutes'
   and d.url like 'http%%'
   and not exists (select 1 from plan_docs x where x.document_id = d.id and coalesce(x.detector, 1) >= 2)"""))
print("RECENT LINKED (docs checked in last 30h)")
for r in q("""select l.project_id, l.document_id, l.page, round(s.w), round(s.h), round(l.score::numeric,1), l.label, l.how,
                     left(regexp_replace(coalesce(s.text,''), '\\s+', ' ', 'g'), 160), p.name, p.municipality_key
                from plan_links l join plan_docs x on x.document_id = l.document_id
                join plan_sheets s on s.document_id = l.document_id and s.page = l.page
                left join pipeline p on p.id::text = l.project_id
               where x.checked_at > now() - interval '30 hours' order by x.checked_at desc limit 40"""):
    print("  ", r)

UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
for u in ["https://northbraddockborough.com/robots.txt", "https://www.northbraddockborough.com/robots.txt",
          "https://www.northbraddockborough.com/notices-base/council-meeting-audio/", "http://northbraddockborough.com/robots.txt"]:
    try:
        r = requests.get(u, timeout=25, headers={"User-Agent": UA}, allow_redirects=True)
        print("NB", u, r.status_code, r.url, len(r.text), r.text[:200].replace("\n", " | ") if "robots" in u else "")
    except Exception as e:
        print("NB", u, "ERR", str(e)[:220])
