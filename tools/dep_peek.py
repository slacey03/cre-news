"""Probe: check a few town pages + plan coverage counts (read only)."""
import os, re, sys
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import psycopg

PAGES = ["https://rosstwpmcpa.gov/", "https://rosstwpmcpa.gov/planning-commission",
         "https://bennertownship.org/planning-zoning/planning-commission/",
         "https://northheidelbergtwp.org/planning-commission/",
         "https://northheidelbergtwp.org/board-of-supervisors-meetings/"]
for page in PAGES:
    try:
        host = "/".join(page.split("/")[:3]); s = PoliteSession(host); r = s.get(page)
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:70], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        print("PG", page, r.status_code, len(links), "links")
        rx = r"\.pdf|\.docx?|planning|agenda|minutes|meeting|supervisor|commission|uploads"
        for t, u in [l for l in links if re.search(rx, l[0] + l[1], re.I)][:45]: print("   ", repr(t), u[:170])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:150])

with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    q = lambda s: c.execute(s).fetchall()
    print("plan_links", q("select count(*), count(distinct project_id) from plan_links"))
    for t in ("plan_links", "plan_sheets", "plan_docs"):
        print(t, "cols", [r[0] for r in q(f"select column_name from information_schema.columns where table_name='{t}' order by ordinal_position")])
    print("plan_docs status", q("select status, count(*) from plan_docs group by 1 order by 2 desc"))
