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
for r in q("""select p.id, left(p.name,90), d.url, d.pages, d.meeting_date, count(*), min(pl.page), max(pl.page) from plan_links pl join pipeline p on p.id::text=pl.project_id
   join documents d on d.id=pl.document_id where pl.document_id='west-brandywine-chester/agenda679c4f73526a' group by 1,2,3,4,5"""): print("WB", r)
for r in q("""select pl.page, pl.score, pl.label, left(regexp_replace(coalesce(ps.text,''), '\\s+', ' ', 'g'), 120) from plan_links pl join plan_sheets ps on ps.document_id = pl.document_id and ps.page = pl.page
   where pl.document_id='west-brandywine-chester/agenda679c4f73526a' order by pl.page"""): print("WBP", r)
for r in q("""select d.id, d.pages, d.source_page, count(distinct pl.page), count(distinct pl.project_id) from plan_links pl join documents d on d.id=pl.document_id
   where pl.how like 'posted by the town%%' group by 1,2,3 having count(distinct pl.page) > 40 order by 3 desc limit 15"""): print("BIG", r)
PAGES = ["http://northfranklin.org/contact-north-franklin/meetings/", "https://www.lehightonborough.org/council-minutes"]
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
        print("   FR", [f.get("src") for f in soup.find_all(["iframe","embed"])]); print("   TEXT", soup.get_text(" ",strip=True)[:900]) if "lehighton" in page else None
        if not links: print("   TEXT", r.text[:600].replace("\n", " "))
    except Exception as e:
        print("PG", page, "ERR", str(e)[:150])
