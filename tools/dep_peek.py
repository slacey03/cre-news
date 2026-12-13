"""Probe: plan coverage counts + link dump for towns that went to 0 (robots.txt checked). Read-only."""
import os, re, sys, urllib.robotparser, requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import psycopg
sys.path.insert(0, "collectors")
from civicplus import UA

with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    print("PLAN links/projects:", c.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
    print("PLAN sheets/docs:", c.execute("select (select count(*) from plan_sheets), (select count(*) from plan_docs), (select count(*) from plan_docs where sheets>0)").fetchone())
    print("PLAN left:", c.execute("""select count(*) from documents d where d.meeting_date >= current_date - 730 and (d.pages >= 3 or d.url ~* '(site|sketch|plan|subdivision|land.?dev|zba|zoning.board)')
          and coalesce(d.kind,'') <> 'minutes' and d.url like 'http%%' and not exists (select 1 from plan_docs x where x.document_id = d.id and coalesce(x.detector,1) >= 2)""").fetchone())
    print("PLAN newest links:")
    for r in c.execute("""select l.project_id, l.document_id, l.page, l.score, l.label, l.how, s.checked_at from plan_links l
                          left join plan_docs s on s.document_id = l.document_id order by s.checked_at desc nulls last limit 15""").fetchall():
        print("  ", r)

_rp = {}
def allowed(u):
    h = urlparse(u).scheme + "://" + urlparse(u).netloc
    if h not in _rp:
        rp = urllib.robotparser.RobotFileParser()
        try: rp.parse(requests.get(h + "/robots.txt", headers={"User-Agent": UA}, timeout=30).text.splitlines())
        except Exception as e: print("robots err", h, e)
        _rp[h] = rp
    return _rp[h].can_fetch(UA, u)

for u in ["https://northheidelbergtwp.org/board-of-supervisors-meetings/", "https://northheidelbergtwp.org/planning-commission/",
          "https://northheidelbergtwp.org/", "https://bennertownship.org/planning-zoning/planning-commission/", "https://bennertownship.org/",
          "https://tobyhannatownshippa.gov/board-of-supervisors-2026/", "https://tobyhannatownshippa.gov/planning-commission-2026/", "https://tobyhannatownshippa.gov/"]:
    if not allowed(u): print("BLOCKED by robots:", u); continue
    try:
        r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
    except Exception as e:
        print("ERR", u, e); continue
    print("\n###", r.status_code, u, "->", r.url, len(r.text))
    soup = BeautifulSoup(r.text, "html.parser")
    for a in soup.find_all("a", href=True):
        h = urljoin(r.url, a["href"].strip())
        t = " ".join(a.get_text(" ").split())[:70]
        if re.search(r"\.pdf|\.docx?|agenda|minute|meeting|planning|zoning|supervisor|wp-content|download|drive\.google|dropbox", h + " " + t, re.I):
            print("  ", t, "|", h[:160])
