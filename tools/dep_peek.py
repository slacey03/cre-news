"""Probe (read-only): plan coverage, zero-found towns, county planning commission packets."""
import os, sys, re, requests, fitz, collections
sys.path.insert(0, "collectors")
import pagewatch as P
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
from urllib import robotparser
import psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
q = lambda s, a=(): c.execute(s, a).fetchall()
print("T links", q("select count(*), count(distinct project_id) from plan_links"))
print("T before 12-16", q("""select count(distinct l.project_id) from plan_links l join plan_sheets s using (document_id, page) where s.created_at < '2026-12-16 00:00'"""))
print("T docs status", q("select status, count(*) from plan_docs group by 1 order by 2 desc limit 8"))
for r in q("""select s.document_id, s.page, round(s.score::numeric,2), s.label, left(regexp_replace(coalesce(s.text,''),'\\s+',' ','g'),140), s.created_at::date,
       (select count(*) from plan_links l where l.document_id=s.document_id and l.page=s.page)
     from plan_sheets s where s.created_at > now() - interval '30 hours' order by s.created_at desc limit 40"""):
    print("S", r)
s = requests.Session(); s.headers["User-Agent"] = UA
def ok(u):
    rp = robotparser.RobotFileParser(); b = re.match(r"https?://[^/]+", u).group(0)
    try:
        rr = s.get(b + "/robots.txt", timeout=30); rp.parse(rr.text.splitlines() if rr.status_code == 200 else [])
    except Exception: return True
    return rp.can_fetch(UA, u)
def get(u):
    for _ in range(3):
        try: return s.get(u, timeout=60)
        except Exception as e: print("E", u, str(e)[:80])
# zero-found town pages
for u in ["https://www.lockhavenpa.gov/government/city-council/agenda-minutes", "https://northcoventrytownship.com/meeting-minutes/",
          "https://www.dicksoncityborough.org/en-US"]:
    r = get(u)
    if not r: continue
    soup = BeautifulSoup(r.text, "html.parser")
    links = [(" ".join(a.get_text(" ", strip=True).split())[:60], urljoin(u, a["href"])) for a in soup.find_all("a", href=True)]
    print("Z", u, r.status_code, "robots ok", ok(u), "iframes", [f.get("src") for f in soup.find_all("iframe")][:5])
    for t, h in links:
        if re.search(r"agenda|minute|meeting|council|planning|document|\.pdf", t + " " + h, re.I): print("ZL", t, "|", h[:170])
# State College CivicClerk
api = "https://statecollegepa.api.civicclerk.com/v1"
r = get(api + "/Events?$filter=startDateTime ge 2026-06-01T00:00:00Z&$orderby=startDateTime desc")
if r is not None:
    print("SC", r.status_code, r.text[:200] if r.status_code != 200 else "")
    if r.status_code == 200:
        v = r.json().get("value", [])
        print("SC events", len(v), collections.Counter((e.get("categoryName"), bool(e.get("publishedFiles"))) for e in v).most_common(20))
# county planning commission pages
for name, u in [("adams", "https://www.adamscountypa.gov/departments/officeofplanninganddevelopment/panningcommission"),
                ("york", "https://ycpc.org/"), ("berks", "https://www.berkspa.gov/departments/planning-commission"),
                ("lebanon", "https://www.lebanoncountypa.gov/departments/planning-department/"),
                ("franklin", "https://www.franklincountypa.gov/index.php?section=planning_planning-commission"),
                ("dauphin", "https://www.tcrpc-pa.org/"),
                ("schuylkill", "https://www.co.schuylkill.pa.us/Offices/PlanningZoning/PlanningZoning.aspx")]:
    r = get(u)
    if r is None: continue
    docs = P.find_docs(r.text, u, "County Planning Commission", {})
    docs = sorted(docs, key=lambda d: str(d["meeting_date"]), reverse=True)
    print("C", name, r.status_code, len(r.text), "robots ok", ok(u), "docs", len(docs))
    for d in docs[:6]: print("CD", name, d["meeting_date"], d["kind"], d["title"][:50], d["url"][-90:])
    if not docs:
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split())
            if re.search(r"agenda|packet|planning commission|meeting|subdivision|land dev|review", t, re.I): print("CL", name, t[:60], "|", urljoin(u, a["href"])[:160])
    for d in [d for d in docs if d["kind"] in ("packet", "agenda")][:2]:
        if not ok(d["url"]): print("CP robots blocks", d["url"]); continue
        x = get(d["url"])
        if x is not None and x.content[:4] == b"%PDF":
            doc = fitz.open(stream=x.content, filetype="pdf")
            big = [i for i, p in enumerate(doc) if max(p.rect.width, p.rect.height) > 1000]
            print("CP", name, d["meeting_date"], doc.page_count, "pages; large:", big[:15])
