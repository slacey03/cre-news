"""Probe: daily launch check (plan coverage + broken town pages)."""
import os, sys, re, requests, psycopg
sys.path.insert(0, "collectors")
import pagewatch as pw
from bs4 import BeautifulSoup
from urllib.parse import urljoin
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}

c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: c.execute(s, a).fetchall()
print("COVER", q("select count(*), count(distinct project_id) from plan_links"))
print("SHEETS", q("select count(*), count(distinct document_id) from plan_sheets"))
print("PLANDOCS", q("select count(*), max(checked_at) from plan_docs"))
print("CHECKED24h", q("select count(*), sum(sheets) from plan_docs where checked_at > now() - interval '36 hours'"))
print("LEFT", q("""select count(*) from documents d
 where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.meta->>'plan_post' = 'true' or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)') and coalesce(d.kind, '') <> 'minutes'
   and d.url like 'http%%' and not exists (select 1 from plan_docs x where x.document_id = d.id)"""))
print("PROJECTS", q("select count(*) from projects"))
for r in q("""select l.project_id, l.document_id, l.page, l.score, l.label, left(regexp_replace(coalesce(s.text,''), '\\s+', ' ', 'g'), 260), s.w, s.h, s.created_at
  from plan_links l join plan_sheets s using (document_id, page) order by s.created_at desc limit 25"""):
    print("NEW", r)

def links(u, pat=None):
    try:
        r = requests.get(u, headers=H, timeout=30)
        print("GET", u, r.status_code, len(r.text))
        s = BeautifulSoup(r.text, "html.parser")
        for a in s.find_all("a", href=True):
            t = a.get_text(" ", strip=True)
            h = urljoin(u, a["href"])
            if not pat or re.search(pat, h + " " + t, re.I):
                print("   A", t[:60], "|", h[:140])
    except Exception as e:
        print("ERR", u, e)

links("https://northheidelbergtwp.org/", r"agenda|minute|supervisor|meeting")
links("https://eastcoventry-pa.gov/", r"meeting|agenda|minute|planning|zoning")
print("ROBOTS", requests.get("https://eastcoventry-pa.gov/robots.txt", headers=H, timeout=30).text[:400])
u = "https://www.sstwp.org/departments/community_development/current_plans.php"
r = requests.get(u, headers=H, timeout=30)
for d in pw.find_docs(r.text, u, "Planning Commission", {"undated": True, "keep": True, "match": r"^(?!.*(agreement|decision|map of)).*(plan|sd\b|ld\b|submission|rev |proposed|development|subdivision)"}):
    try:
        x = requests.get(d["url"], headers=H, timeout=60)
        print("SS", x.status_code, x.headers.get("content-type"), len(x.content), x.content[:8], d["title"][:50], d["url"][-70:])
    except Exception as e:
        print("SS ERR", d["url"], e)
