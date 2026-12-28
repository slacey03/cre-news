"""Probe (read only): check suspect plan links; Upper Uwchlan AMID=56; North Franklin meetings."""
import os, re, psycopg, requests
from bs4 import BeautifulSoup
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
cols = [r[0] for r in c.execute("select column_name from information_schema.columns where table_name='projects'").fetchall()]
print("PCOLS", cols)
for pid in ["78ecb86187810727", "10ac4b2d849ad1cc", "530413311735a02e", "75c5b3d536ad8dd7"]:
    r = c.execute("select id, name, address, applicant from pipeline where id::text=%s", (pid,)).fetchone()
    print("PROJ", pid, str(r)[:300])
    print("  LINKS", c.execute("select document_id, page, how, label from plan_links where project_id=%s", (pid,)).fetchall())
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
s = requests.Session(); s.headers["User-Agent"] = UA
print(s.get("https://www.upperuwchlan-pa.gov/robots.txt", timeout=30).text[:600])
for u in ["https://www.upperuwchlan-pa.gov/Archive.aspx?AMID=56", "http://northfranklin.org/contact-north-franklin/meetings/"]:
    r = s.get(u, timeout=30); print("PAGE", u, r.status_code, len(r.text))
    soup = BeautifulSoup(r.text, "html.parser")
    for sel in soup.find_all("select"):
        lab = sel.find_previous("label")
        print(" SELECT", sel.get("id"), lab.get_text(" ", strip=True) if lab else None)
        for o in sel.find_all("option")[:60]: print("   OPT", o.get("value"), o.get_text(" ", strip=True)[:100])
    for a in soup.find_all("a", href=True):
        h = a["href"]
        if re.search(r"ViewFile|\.pdf|minute|agenda|meeting|20\d\d", h, re.I): print(" A", h, a.get_text(" ", strip=True)[:80])
