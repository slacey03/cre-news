"""Probe: plan coverage + why some watched pages list 0 dated documents. Read-only."""
import os, re, sys, requests, psycopg
sys.path.insert(0, "collectors")
from bs4 import BeautifulSoup
from urllib.parse import urljoin
def mask(s): return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", str(s))
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, *a: c.execute(s, a).fetchall()
print("COVERAGE", q("select count(*), count(distinct project_id) from plan_links"))
print("YDAY", q("""select count(distinct l.project_id) from plan_links l join plan_sheets s using (document_id, page)
                   where s.created_at < date_trunc('day', now())"""))
print("SHEETS", q("select count(*), count(distinct document_id) from plan_sheets"))
print("STATUS", q("select status, coalesce(detector,1), count(*) from plan_docs group by 1,2 order by 3 desc"))
print("LEFT", q("""select count(*), count(*) filter (where exists (select 1 from projects p where p.document_id=d.id)) from documents d
  where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)')
  and coalesce(d.kind,'') <> 'minutes' and d.url like 'http%%'
  and not exists (select 1 from plan_docs x where x.document_id=d.id and coalesce(x.detector,1) >= 2)"""))
print("PROJECTS", q("select count(*) from projects"))
for r in q("""select l.project_id, l.document_id, l.page, l.score, l.label, l.how, left(coalesce(s.text,''),160), s.created_at::date, p.name, d.municipality
              from plan_links l join plan_sheets s using (document_id, page) left join projects p on p.id::text = l.project_id
              left join documents d on d.id = l.document_id order by s.created_at desc limit 25"""):
    print("NEW", mask(r))
H = {"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"}
for u in ["https://tobyhannatownshippa.gov/board-of-supervisors-2026/", "https://tobyhannatownshippa.gov/planning-commission-2026/",
          "https://www.cityofarnoldpa.org/agenda-and-meeting-minutes", "https://northheidelbergtwp.org/planning-commission/",
          "https://northheidelbergtwp.org/board-of-supervisors-meetings/", "https://bennertownship.org/planning-zoning/planning-commission/"]:
    try:
        r = requests.get(u, headers=H, timeout=40); s = BeautifulSoup(r.text, "html.parser")
        print("PAGE", u, r.status_code)
        for a in s.find_all("a", href=True):
            h = a["href"]
            if re.search(r"\.pdf|download|wp-content|/files?/|DocumentCenter", h, re.I):
                print("   ", mask(a.get_text(" ", strip=True)[:70]), "|", urljoin(u, h)[:160])
    except Exception as e: print("FAIL", u, e)
