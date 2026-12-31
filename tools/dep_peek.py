"""Probe: daily check."""
import os, re, psycopg, requests
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
print("LINKS", c.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
print("SHEETS", c.execute("select count(*) from plan_sheets").fetchone())
for r in c.execute("""select l.project_id, l.document_id, l.page, l.score, l.label, l.how, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),160)
  from plan_links l join plan_sheets s on s.document_id=l.document_id and s.page=l.page where s.created_at > now() - interval '3 days' order by s.created_at desc limit 25""").fetchall(): print("NEW", r)
for r in c.execute("""select split_part(document_id,'/',1), count(distinct project_id) from plan_links group by 1 order by 2 desc limit 12""").fetchall(): print("TOP", r)
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
for u in ["https://northcoventrytownship.com/robots.txt", "https://northcoventrytownship.com/", "https://northcoventrytownship.com/sitemap.xml", "https://northcoventrytownship.com/wp-sitemap.xml"]:
    try:
        r = requests.get(u, headers=H, timeout=30)
        print("GET", u, r.status_code, r.url, len(r.text))
        if u.endswith("robots.txt"): print(r.text[:800])
        else:
            for m in sorted(set(re.findall(r'href=["\']([^"\']+)', r.text) + re.findall(r'<loc>([^<]+)', r.text))):
                if re.search(r'minut|agenda|meeting|planning|supervis|download|sitemap', m, re.I): print("  L", m)
    except Exception as e: print("ERR", u, e)
