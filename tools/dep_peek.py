"""Probe: daily check."""
import os, re, requests, psycopg
from urllib.parse import urljoin
from bs4 import BeautifulSoup
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, a=(): c.execute(s, a).fetchall()
print("COV", q("select count(*), count(distinct project_id) from plan_links"))
print("SHEETS", q("select count(*), count(distinct document_id) from plan_sheets"))
print("NEWDOCS (checked since 12-31, with sheets), by town:")
for r in q("""select d.municipality_key, d.board, left(d.title,60), x.sheets, x.document_id,
                 (select count(*) from plan_links l where l.document_id=x.document_id), (select count(distinct project_id) from plan_links l where l.document_id=x.document_id)
            from plan_docs x join documents d on d.id=x.document_id where x.checked_at >= '2026-12-31' and x.sheets>0 order by x.sheets desc"""):
    print(" ", r)
print("LABELS sample of linked sheets from new docs:")
for r in q("""select l.document_id, l.page, l.score, left(coalesce(l.label,''),60), left(coalesce(s.text,''),140)
            from plan_links l join plan_docs x on x.document_id=l.document_id join plan_sheets s on s.document_id=l.document_id and s.page=l.page
            where x.checked_at >= '2026-12-31' order by random() limit 40"""):
    print(" ", [str(v).replace('\n',' ') for v in r])
for u in ["https://www.cumrutownship.org/robots.txt", "https://www.cumrutownship.org/"]:
    try:
        r = requests.get(u, headers=H, timeout=30); print("GET", u, r.status_code, r.url)
        if u.endswith("robots.txt"): print(r.text[:500]); continue
        s = BeautifulSoup(r.text, "html.parser")
        for a in s.find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split()); h = urljoin(r.url, a["href"])
            if re.search(r"minute|agenda|planning|commission|zoning|meeting|board", t + h, re.I): print("  ", t[:60], "|", h)
    except Exception as e: print("ERR", u, e)
