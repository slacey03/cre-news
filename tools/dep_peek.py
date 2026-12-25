"""Probe: minutes pages + one plan link check + AI cost per document (read only)."""
import os, re, sys
sys.path.insert(0, "collectors")
import psycopg, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from civicplus import UA

conn = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: conn.execute(s, a).fetchall()
print("PROJ", [str(x)[:500] for x in q("select to_jsonb(p) - 'embedding' from projects p where p.id in ('960e52a91fd7af99','75fc12915038a21b')")])
print("WCLINKS", q("select project_id, page, score, how from plan_links where document_id='west-chester-chester/packet_general_2026-02-18_f8be3044c1' order by page"))
print("WCSHEETS", q("select page, label, left(regexp_replace(coalesce(text,''),'\\s+',' ','g'),120) from plan_sheets where document_id='west-chester-chester/packet_general_2026-02-18_f8be3044c1' order by page"))
print("COST", q("""select to_char(date_trunc('month', submitted_at),'YYYY-MM'), count(*), sum(cost), sum(jsonb_array_length(doc_ids)) from extract_batches where cost is not null group by 1 order by 1"""))
H = {"User-Agent": UA}
for page in ["https://www.macungie.pa.us/council_minutes.html", "https://plainfieldtownship.org/bos-minutes.html",
             "https://www.uppermilford.net/", "http://northfranklin.org/contact-north-franklin/meetings/"]:
    try:
        r = requests.get(page, headers=H, timeout=40)
        soup = BeautifulSoup(r.text, "html.parser")
        print("PG", page, r.status_code, len(r.text), r.url, r.text.lower().count(".pdf"))
        n = 0
        for a in soup.find_all("a", href=True):
            t, u = a.get_text(" ", strip=True)[:70], urljoin(r.url, a["href"])
            if re.search(r"minute|agenda|meeting|\.pdf|plan|zoning|drive", t + u, re.I) and n < 40: print("   A", repr(t), u[:160]); n += 1
        for f in soup.find_all("iframe"): print("   IFR", f.get("src", "")[:160])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:200])
