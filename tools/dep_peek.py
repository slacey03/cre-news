"""Probe: remove 3 false-positive plan sheets; find North Franklin minutes; Lehighton page text."""
import os, re, sys, requests
sys.path.insert(0, "collectors")
import psycopg
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin

SB, KEY = os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"]
conn = psycopg.connect(os.environ["SUPABASE_DB_URL"])
DOC = "west-brandywine-chester/agenda679c4f73526a"
BAD = [76, 146, 562]   # township location maps + trails map, not the project's site plan
paths = [p for (p,) in conn.execute("select path from plan_sheets where document_id=%s and page = any(%s)", (DOC, BAD)).fetchall()]
print("PATHS", paths)
conn.execute("delete from plan_links where document_id=%s and page = any(%s)", (DOC, BAD))
conn.execute("delete from plan_sheets where document_id=%s and page = any(%s)", (DOC, BAD))
conn.commit()
r = requests.delete(f"{SB}/storage/v1/object/plans", json={"prefixes": paths}, timeout=60, headers={"Authorization": f"Bearer {KEY}", "apikey": KEY})
print("STORAGE", r.status_code, len(r.json()) if r.ok else r.text[:200])
print("LINKS", conn.execute("select count(*), count(distinct project_id) from plan_links").fetchall())

s = PoliteSession("https://northfranklin.org")
for u in ["https://northfranklin.org/robots.txt",
          "https://northfranklin.org/wp-json/wp/v2/pages?search=minutes&per_page=50&_fields=link,title,modified",
          "https://northfranklin.org/wp-json/wp/v2/pages?search=meeting&per_page=50&_fields=link,title,modified"]:
    try:
        r = s.get(u); print("NF", u, r.status_code); print(r.text[:2500])
    except Exception as e: print("NF", u, "ERR", str(e)[:150])
s = PoliteSession("https://www.lehightonborough.org")
r = s.get("https://www.lehightonborough.org/council-minutes")
soup = BeautifulSoup(r.text, "html.parser")
t = soup.get_text(" ", strip=True); i = t.find("Agenda / Minutes")
print("LT", t[i:i + 2500])
