"""Probe (read only): plan coverage, recent sheets, North Franklin meetings page."""
import os, re, psycopg, requests
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("LINKS", c.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
print("DOCS", c.execute("select count(*), count(*) filter (where sheets>0) from plan_docs").fetchone())
for r in c.execute("""select s.document_id, s.page, round(s.score::numeric,2), s.label, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),160),
  (select string_agg(project_id, ',') from plan_links l where l.document_id=s.document_id and l.page=s.page)
  from plan_sheets s join plan_docs x on x.document_id=s.document_id
  where x.checked_at > now() - interval '3 days' and x.sheets > 0 order by s.document_id, s.page limit 60""").fetchall():
    print("SHEET", r)
for r in c.execute("""select l.document_id, l.page, l.project_id, l.created_at from plan_links l order by l.created_at desc nulls last limit 25""").fetchall() if 'created_at' in [x[0] for x in c.execute("select column_name from information_schema.columns where table_name='plan_links'").fetchall()] else []:
    print("NEWLINK", r)
print("PLCOLS", [x[0] for x in c.execute("select column_name from information_schema.columns where table_name='plan_links'").fetchall()])
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
for u in ["https://northfranklin.org/contact-north-franklin/meetings/", "https://northfranklin.org/news/"]:
    try:
        r = requests.get(u, timeout=30, headers={"User-Agent": UA})
        print("NF", u, r.status_code, len(r.text))
        for h in sorted(set(re.findall(r'href="([^"]+)"', r.text))):
            if re.search(r'minute|agenda|meeting|\.pdf|202[4-7]', h, re.I): print("NFLINK", h)
    except Exception as e: print("NF", u, e)
