"""Probe: Google Drive support in the page watcher (Arnold) + Tobyhanna's links. Read-only on the database."""
import os, re, sys, requests, psycopg
sys.path.insert(0, "collectors")
from bs4 import BeautifulSoup
from urllib.parse import urljoin
def mask(s): return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", str(s))
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: c.execute(s, a).fetchall()
print("AT_YDAY_REPORT", q("""select count(distinct l.project_id) from plan_links l join plan_sheets s using (document_id, page)
                   where s.created_at < '2026-12-13 12:40+00'"""))
print("BY_DAY", q("""select s.created_at::date, count(distinct l.project_id) from plan_links l join plan_sheets s using (document_id, page)
                   group by 1 order by 1 desc limit 6"""))
import pagewatch
site = next(s for s in pagewatch.SITES if s[0] == "arnold-westmoreland")
print("ARNOLD new:", pagewatch.collect(site))
import json
idx = json.load(open("data/arnold-westmoreland/documents.json"))
for k, v in list(idx.items())[:12]: print("  ", k, v["meeting_date"], v["title"][:50], v.get("pages"), v.get("chars"))
H = {"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"}
for u in ["https://tobyhannatownshippa.gov/board-of-supervisors-2026/", "https://tobyhannatownshippa.gov/planning-commission-2026/"]:
    r = requests.get(u, headers=H, timeout=40); s = BeautifulSoup(r.text, "html.parser")
    main = s.find("main") or s.find("article") or s
    print("PAGE", u, r.status_code)
    for a in main.find_all("a", href=True):
        print("   ", mask(a.get_text(" ", strip=True)[:60]), "|", urljoin(u, a["href"])[:150])
    print("  IFRAMES", [f.get("src") for f in s.find_all("iframe")][:5])
    print("  TEXT", mask(main.get_text(" ", strip=True)[:800]))
