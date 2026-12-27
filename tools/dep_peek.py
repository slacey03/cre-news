"""Probe (read only): plan coverage + town page checks."""
import os, re, sys
sys.path.insert(0, "collectors")
import psycopg
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, a=(): c.execute(s, a).fetchall()
print("COVERAGE", q("select count(*), count(distinct project_id) from plan_links"))
print("DOCS", q("select count(*), count(*) filter (where sheets>0), max(checked_at) from plan_docs"))
print("BYDAY", q("select checked_at::date, count(*), count(*) filter (where sheets>0) from plan_docs where checked_at > now()-interval '6 days' group by 1 order by 1"))
for r in q("""select l.project_id, l.document_id, l.page, l.label, round(l.score::numeric,2), l.how, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),160), d.url
              from plan_links l join plan_docs x on x.document_id=l.document_id join plan_sheets s on s.document_id=l.document_id and s.page=l.page
              join documents d on d.id=l.document_id where x.checked_at > now()-interval '4 days' order by x.checked_at desc limit 25"""):
    print("NEW", r)
for page in ["https://northfranklin.org/", "https://northfranklin.org/sitemap.xml", "https://tinicumtownship.org/"]:
    try:
        host = "/".join(page.split("/")[:3]); s = PoliteSession(host); r = s.get(page)
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:60], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)] + [("LOC", l.get_text()) for l in soup.find_all("loc")]
        print("PG", page, r.status_code, len(links))
        for t, u in [l for l in links if re.search(r"minute|agenda|meeting|sitemap|planning", l[0] + l[1], re.I)][:40]: print("   ", repr(t), u[:150])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:200])
