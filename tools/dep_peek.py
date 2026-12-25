"""Probe: plan coverage + town pages that went empty (read only)."""
import os, re, sys
sys.path.insert(0, "collectors")
import psycopg, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from civicplus import UA

conn = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: conn.execute(s, a).fetchall()
print("COVER", q("select count(*), count(distinct project_id) from plan_links"))
print("DOCS", q("select count(*), sum(sheets) from plan_docs"))
for r in q("""select pl.project_id, pl.document_id, pl.page, pl.score, pl.label, pl.how, left(regexp_replace(coalesce(ps.text,''),'\\s+',' ','g'),220)
              from plan_links pl left join plan_sheets ps on ps.document_id=pl.document_id and ps.page=pl.page
              order by random() limit 25"""):
    print("LINK", r)

H = {"User-Agent": UA}
for page in ["https://www.whitehalltownship.org/boc-minutes", "https://www.lehightonborough.org/council-minutes",
             "https://www.nazarethboroughpa.com/council-minutes", "https://northfranklin.org/",
             "https://www.macungie.pa.us/", "https://plainfieldtownship.org/"]:
    try:
        r = requests.get(page, headers=H, timeout=40)
        soup = BeautifulSoup(r.text, "html.parser")
        print("PG", page, r.status_code, len(r.text), r.url)
        for s in soup.find_all(["iframe", "script"], src=True)[:15]: print("   SRC", s.name, s["src"][:160])
        for a in soup.find_all("a", href=True):
            t, u = a.get_text(" ", strip=True)[:70], urljoin(page, a["href"])
            if re.search(r"minute|agenda|meeting|\.pdf|plan|zoning|20\d\d", t + u, re.I): print("   A", repr(t), u[:160])
        m = re.findall(r"[\"'](https?://[^\"']*(?:docs|files|drive|pdf|minutes)[^\"']*)[\"']", r.text, re.I)
        for u in list(dict.fromkeys(m))[:15]: print("   RAW", u[:170])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:200])
