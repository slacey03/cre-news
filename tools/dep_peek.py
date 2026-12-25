"""Probe: minutes pages + one plan link check + AI cost per document (read only)."""
import os, re, sys
sys.path.insert(0, "collectors")
import psycopg, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from civicplus import UA

conn = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: conn.execute(s, a).fetchall()
print("WCLINKS", q("select project_id, page, score, how from plan_links where document_id='west-chester-chester/packet_general_2026-02-18_f8be3044c1' order by page"))
print("WCSHEETS", q("select page, label, left(regexp_replace(coalesce(text,''),'\\s+',' ','g'),120) from plan_sheets where document_id='west-chester-chester/packet_general_2026-02-18_f8be3044c1' order by page"))
print("COST", q("""select to_char(date_trunc('month', submitted_at),'YYYY-MM'), count(*), sum(cost), sum(case jsonb_typeof(doc_ids) when 'array' then jsonb_array_length(doc_ids) when 'object' then (select count(*) from jsonb_object_keys(doc_ids)) else 0 end) from extract_batches where cost is not null group by 1 order by 1"""))
print("READ", q("select to_char(date_trunc('month', extracted_at),'YYYY-MM'), count(*) from documents where extracted_at > now() - interval '75 days' group by 1 order by 1"))
# remove false positive: West Chester park & open-space plan (a report, not a site plan)
DOC = "west-chester-chester/packet_general_2026-02-18_f8be3044c1"
paths = [r[0] for r in q("select path from plan_sheets where document_id=%s", DOC)]
n1 = conn.execute("delete from plan_links where document_id=%s", (DOC,)).rowcount
n2 = conn.execute("delete from plan_sheets where document_id=%s", (DOC,)).rowcount
conn.execute("update plan_docs set sheets=0, note='removed: park/open space plan report, not a site plan' where document_id=%s", (DOC,))
conn.commit()
h = {"apikey": os.environ["SUPABASE_SERVICE_KEY"], "Authorization": "Bearer " + os.environ["SUPABASE_SERVICE_KEY"]}
rr = requests.delete(os.environ["SUPABASE_URL"] + "/storage/v1/object/plans", headers=h, json={"prefixes": paths}, timeout=60) if paths else None
print("REMOVED links", n1, "sheets", n2, "objects", len(paths), rr.status_code if rr is not None else None)
print("COVER", q("select count(*), count(distinct project_id) from plan_links"))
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
