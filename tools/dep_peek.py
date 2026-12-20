"""Probe (read-only): plan coverage + Centre Twp (Berks) site check."""
import os, sys, re, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
import requests
c = connect()
q = lambda s: c.execute(s).fetchall()
print("PLANS", q("select count(*), count(distinct project_id) from plan_links"))
print("SHEETS", q("select count(*), count(distinct document_id) from plan_sheets"))
print("DOCS", q("select status, count(*) from plan_docs group by 1 order by 2 desc limit 8"))
print("NEW24h", q("select count(*), count(distinct document_id) from plan_sheets where created_at > now() - interval '30 hours'"))
for r in q("""select s.document_id, s.page, round(s.score::numeric,2), s.label, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),140), d.municipality_key
              from plan_sheets s join documents d on d.id=s.document_id where s.created_at > now() - interval '30 hours' order by s.created_at desc limit 25"""):
    print("NEWSHEET", r)
for r in q("""select l.project_id, l.document_id, l.page, round(l.score::numeric,2), l.label, l.how from plan_links l join plan_sheets s using (document_id, page)
              where s.created_at > now() - interval '30 hours' limit 25"""):
    print("NEWLINK", r)
UA = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0)"}
for u in ["https://centretownship.com/robots.txt", "https://centretownship.com/", "https://centretownship.com/minutes/", "https://centretownship.com/meetings/", "https://centretownship.com/wp-sitemap.xml", "https://centretownship.com/sitemap.xml", "https://centretownship.com/sitemap_index.xml"]:
    try:
        r = requests.get(u, headers=UA, timeout=30)
        print("GET", u, r.status_code, r.url, len(r.text))
        if "robots" in u: print(r.text[:400])
        else:
            links = sorted(set(re.findall(r'href="([^"]+)"', r.text)))
            print("  LINKS", [l for l in links if re.search(r'minute|meeting|agenda|supervisor|planning|zoning|sitemap|\.pdf', l, re.I)][:60])
            for l in re.findall(r'<loc>([^<]+)</loc>', r.text)[:80]: print("  LOC", l)
    except Exception as e:
        print("GET", u, "ERR", e)
