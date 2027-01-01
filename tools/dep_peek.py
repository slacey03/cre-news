"""Probe: remove report pages from plan sheets; peek Upper Uwchlan AMID=56."""
import os, re, sys, requests, psycopg
sys.path.insert(0, "tools")
from plan_sheets import is_report_page
from bs4 import BeautifulSoup
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
SB, KEY = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
SENT = r"[a-z]{3,}[.] +[A-Z][a-z]"
print("BEFORE", c.execute("select count(*), count(distinct project_id) from plan_links").fetchall(), c.execute("select count(*) from plan_sheets").fetchall())
kill = []
for d, p, t, path in c.execute("select document_id, page, text, path from plan_sheets").fetchall():
    t = t or ""
    if is_report_page(t) or re.search(r"project tracking updated", t, re.I) or \
       (re.search(r"ewingcole|campus master plan", t, re.I) and len(re.findall(SENT, t)) >= 2):
        kill.append((d, p, path))
print("REMOVE", len(kill), "docs", len({k[0] for k in kill}))
paths = [k[2] for k in kill]
for i in range(0, len(paths), 100):
    r = requests.delete(f"{SB}/storage/v1/object/plans", json={"prefixes": paths[i:i+100]},
                        headers={"Authorization": f"Bearer {KEY}", "apikey": KEY}, timeout=60)
    print("storage", r.status_code, len(r.json()) if r.ok else r.text[:100])
with c.transaction():
    for d, p, _ in kill:
        c.execute("delete from plan_links where document_id=%s and page=%s", (d, p))
        c.execute("delete from plan_sheets where document_id=%s and page=%s", (d, p))
    c.execute("update plan_docs x set sheets = (select count(*) from plan_sheets s where s.document_id = x.document_id) where x.document_id = any(%s)", (list({k[0] for k in kill}),))
print("AFTER", c.execute("select count(*), count(distinct project_id) from plan_links").fetchall(), c.execute("select count(*) from plan_sheets").fetchall())
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
r = requests.get("https://www.upperuwchlan-pa.gov/Archive.aspx?AMID=56", headers=H, timeout=30)
print("UU", r.status_code, len(r.text))
s = BeautifulSoup(r.text, "html.parser")
for a in s.find_all("a", href=True):
    if re.search(r"ADID=|ViewFile", a["href"]): print("  ", " ".join(a.get_text(" ", strip=True).split())[:90], "|", a["href"])
for sel in s.find_all("select"):
    print(" SELECT", sel.get("id"), len(sel.find_all("option")))
    for o in sel.find_all("option")[:60]: print("    ", o.get("value"), " ".join(o.get_text(" ", strip=True).split())[:90])
