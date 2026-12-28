"""Probe (read only): plan coverage, recent sheets, North Franklin pages."""
import os, re, psycopg, requests
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("LINKS", c.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
print("DOCS", c.execute("select count(*), count(*) filter (where sheets>0) from plan_docs").fetchone())
for r in c.execute("""select s.document_id, s.page, round(s.w), round(s.h), round(s.score::numeric,2), s.label, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),140), d.url,
  (select string_agg(project_id, ',') from plan_links l where l.document_id=s.document_id and l.page=s.page)
  from plan_sheets s join plan_docs x on x.document_id=s.document_id join documents d on d.id=s.document_id
  where x.checked_at > now() - interval '30 hours' order by s.document_id, s.page""").fetchall():
    print("SHEET", r)
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
for u in ["https://northfranklin.org/", "https://northfranklin.org/robots.txt"]:
    try:
        r = requests.get(u, timeout=30, headers={"User-Agent": UA})
        print("NF", u, r.status_code, len(r.text))
        if u.endswith("/"):
            for h in sorted(set(re.findall(r'href="([^"]+)"', r.text))):
                if re.search(r'minute|agenda|meeting|plan|zoning|news|202', h, re.I): print("NFLINK", h)
        else: print(r.text[:400])
    except Exception as e: print("NF", u, e)
