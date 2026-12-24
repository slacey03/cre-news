"""Probe: plan coverage + spot check, and two collector pages (read only)."""
import os, re, sys
sys.path.insert(0, "collectors")
import psycopg
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin

conn = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: conn.execute(s, a).fetchall()
print("LINKS", q("select count(*), count(distinct project_id) from plan_links"))
print("DOCS", q("select status, count(*) from plan_docs group by 1 order by 2 desc limit 8"))
print("LASTCHECK", q("select max(checked_at) from plan_docs"))
rows = q("""select pl.project_id, pl.document_id, pl.page, pl.score, pl.label, pl.how, left(regexp_replace(coalesce(ps.text,''), '\\s+', ' ', 'g'), 220),
                   ps.created_at, ps.w, ps.h
              from plan_links pl join plan_sheets ps on ps.document_id = pl.document_id and ps.page = pl.page
             where ps.created_at > now() - interval '30 hours' order by random() limit 25""")
for r in rows: print("NEW", r)
print("SUSPECT", q("""select count(*) from plan_links pl join plan_sheets ps on ps.document_id = pl.document_id and ps.page = pl.page
  where ps.text ~* '(dear (mr|ms|sir|board)|sincerely|very truly yours|re:\\s)' and ps.text !~* '(sheet \\d|scale|north arrow|legend|zoning data)'"""))
for r in q("""select pl.project_id, pl.document_id, pl.page, pl.score, left(regexp_replace(ps.text, '\\s+', ' ', 'g'), 200) from plan_links pl join plan_sheets ps on ps.document_id = pl.document_id and ps.page = pl.page
  where ps.text ~* '(dear (mr|ms|sir|board)|sincerely|very truly yours)' and ps.text !~* '(sheet \\d|scale|north arrow|legend|zoning data)' limit 15"""):
    print("SUS", r)

PAGES = ["https://northfranklin.org/", "https://northfranklin.org/sitemap.xml", "https://northfranklin.org/wp-sitemap.xml",
         "https://www.lehightonborough.org/council-minutes", "https://www.lehightonborough.org/"]
for page in PAGES:
    try:
        host = "/".join(page.split("/")[:3]); s = PoliteSession(host); r = s.get(page)
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:70], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        locs = [l.get_text() for l in soup.find_all("loc")]
        print("PG", page, r.status_code, len(r.text), len(links), "links", len(locs), "locs")
        rx = r"\.pdf|minute|agenda|meeting|planning|zoning|2026|2025"
        for t, u in [l for l in links if re.search(rx, l[0] + l[1], re.I)][:50]: print("   ", repr(t), u[:160])
        for u in [l for l in locs if re.search(rx, l, re.I)][:50]: print("   LOC", u)
        if not links: print("   TEXT", r.text[:600].replace("\n", " "))
    except Exception as e:
        print("PG", page, "ERR", str(e)[:150])
