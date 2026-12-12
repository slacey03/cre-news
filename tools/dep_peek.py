"""Probe: plan coverage, plan spot-check, problem towns. Emails never printed."""
import os, sys, re, subprocess
sys.path.insert(0, os.path.dirname(__file__)); sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from db import connect
conn = connect()
q = lambda s, *a: conn.execute(s, a).fetchall()
from pagewatch import find_docs
from civicplus import PoliteSession as PS
for u in ["https://peterstownship.com/525/Plans-Under-Review", "https://newhanoverpa.gov/departments/planning/active_plans.php"]:
    try:
        r = PS(u.split("/",3)[0]+"//"+u.split("/")[2]).get(u); docs = find_docs(r.text, u, "Planning Commission", fallback_date=__import__("datetime").date.today())
        print("FIND", u, r.status_code, len(docs)); [print("   ", d["meeting_date"], d["kind"], d["title"][:70], d["url"][-70:]) for d in docs[:45]]
    except Exception as e: print("FIND ERR", u, e)
print("COVERAGE", q("select count(*), count(distinct project_id) from plan_links"))
print("SHEETS", q("select count(*), count(distinct document_id) from plan_sheets"))
print("DOCS checked", q("select count(*), sum((status='ok')::int) from plan_docs"))
print("by status", q("select status, count(*) from plan_docs group by 1 order by 2 desc limit 8"))
print("LEFT", q("""select count(*) from documents d where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)') and coalesce(d.kind,'') <> 'minutes'
   and d.url like 'http%%' and not exists (select 1 from plan_docs x where x.document_id = d.id and coalesce(x.detector,1) >= 2)"""))
print("links by day", q("select s.created_at::date, count(*) from plan_links l join plan_sheets s using (document_id, page) group by 1 order by 1 desc limit 6"))
print("\nSPOT CHECK (newest links)")
for r in q("""select l.project_id, p.name, l.document_id, l.page, round(l.score::numeric,2), l.label, l.how, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),220), d.title
              from plan_links l join plan_sheets s using (document_id, page) left join projects p on p.id::text = l.project_id left join documents d on d.id = l.document_id
              order by s.created_at desc limit 25"""):
    print(" ", r)
print("\nLOW SCORE links", q("select count(*) from plan_links where score < 0.5"))
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
os.environ["LOOKBACK_DAYS"] = "190"
print("\nPAGEWATCH TEST")
out = subprocess.run([sys.executable, "-u", "collectors/pagewatch.py", "tobyhanna-monroe", "benner-centre", "north-heidelberg-berks"], capture_output=True, text=True, timeout=1500)
print(EMAIL.sub("[email]", (out.stdout + out.stderr)[-5000:]))
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
for base, paths in [("https://northheidelbergtwp.org", ["/", "/sitemap.xml", "/wp-sitemap.xml"]),
                    ("https://tobyhannatownshippa.gov", ["/", "/board-of-supervisors-2026/", "/planning-commission-2026/"]),
                    ("https://bennertownship.org", ["/planning-zoning/planning-commission/"])]:
    s = PoliteSession(base)
    for p in paths:
        try:
            r = s.get(base + p)
            print(f"\n== {base+p} {r.status_code} {len(r.text)}")
            if "xml" in p:
                print("\n".join(x for x in re.findall(r"<loc>([^<]+)</loc>", r.text) if re.search(r"agenda|minute|meeting|supervisor|planning|zoning|sitemap", x, re.I))[:3000]); continue
            soup = BeautifulSoup(r.text, "html.parser")
            seen = set()
            for a in soup.find_all("a", href=True):
                h = urljoin(base + p, a["href"]); t = a.get_text(" ", strip=True)[:60]
                if h in seen or not re.search(r"agenda|minute|meeting|supervisor|planning|zoning|\.pdf", h + " " + t, re.I): continue
                seen.add(h); print("  ", t, "|", h[:160])
                if len(seen) > 45: break
        except Exception as e:
            print("!", base + p, str(e)[:150])
