"""Probe (read-only): plan coverage, recent plan sheets, Upper Uwchlan LD archive."""
import os, sys, re, psycopg, requests
sys.path.insert(0, "collectors")
from civicplus import UA
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, a=(): c.execute(s, a).fetchall()
print("T links", q("select count(*), count(distinct project_id) from plan_links"))
print("T before today", q("""select count(distinct l.project_id) from plan_links l join plan_sheets s using (document_id, page)
   where s.created_at < '2026-12-15 03:00'"""))
print("T projects total", q("select count(*) from projects"))
print("T docs status", q("select status, count(*) from plan_docs group by 1 order by 2 desc limit 8"))
for r in q("""select s.document_id, s.page, round(s.score::numeric,2), s.label, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),160), s.created_at::date,
       (select count(*) from plan_links l where l.document_id=s.document_id and l.page=s.page), d.municipality
     from plan_sheets s left join documents d on d.id=s.document_id where s.created_at > now() - interval '3 days' order by s.created_at desc limit 60"""):
    print("S", r)
u = "https://www.uwchlan.com"  # placeholder, real host found below
for host in ["https://www.upperuwchlan-pa.gov", "https://www.upperuwchlan.org"]:
    try:
        r = requests.get(host + "/Archive.aspx?AMID=56", headers={"User-Agent": UA}, timeout=30)
        print("U", host, r.status_code, len(r.text), re.findall(r'href="(Archive\.aspx\?ADID=\d+)"[^>]*>([^<]{0,80})', r.text)[:40])
    except Exception as e:
        print("U", host, "err", str(e)[:100])
