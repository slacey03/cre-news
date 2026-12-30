"""Probe: daily check (plan stats, problem towns)."""
import os, re, requests, psycopg
from bs4 import BeautifulSoup
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0)"
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: c.execute(s, a).fetchall()
print("LINKS", q("select count(*), count(distinct project_id), count(distinct document_id) from plan_links"))
print("SHEETS", q("select count(*), count(*) filter (where created_at > now() - interval '1 day') from plan_sheets"))
print("DOCS", q("select count(*), max(checked_at) from plan_docs"))
print("LEFT", q("""select count(*) from documents d
 where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.meta->>'plan_post' = 'true' or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)') and coalesce(d.kind, '') <> 'minutes'
   and d.url like 'http%%'
   and not exists (select 1 from plan_docs x where x.document_id = d.id and coalesce(x.detector, 1) >= 2 and coalesce(x.note, '') <> '>120 MB')"""))
for r in q("""select l.project_id, l.document_id, l.page, l.score, l.label, l.how, s.w, s.h, left(regexp_replace(coalesce(s.text,''), '\\s+', ' ', 'g'), 260)
  from plan_links l join plan_sheets s using (document_id, page) where s.created_at > now() - interval '2 days' order by random() limit 25"""):
    print("NEW", r)
def links(url, pat):
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=30)
        print("GET", url, r.status_code, r.url)
        s = BeautifulSoup(r.text, "html.parser")
        seen = set()
        for a in s.find_all("a", href=True):
            t = (a.get_text(" ", strip=True) + " " + a["href"])
            if re.search(pat, t, re.I) and a["href"] not in seen:
                seen.add(a["href"]); print("  A", a.get_text(" ", strip=True)[:60], "|", a["href"][:150])
    except Exception as e:
        print("GET", url, "ERR", str(e)[:200])
for u in ["https://robots.txt", ]: pass
links("https://www.altoonapa.gov/", r"minute|agenda|council|planning")
links("https://www.altoonapa.gov/robots.txt", r"x^")
links("https://northfranklin.org/", r"minute|agenda|meeting")
links("https://birdsboropa.org/", r"minute|agenda|council|planning")
links("https://birdsboropa.org/council/", r"minute|agenda")
