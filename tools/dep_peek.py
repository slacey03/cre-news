"""Probe: daily check 2."""
import os, re, requests, psycopg
from urllib.parse import urljoin
from bs4 import BeautifulSoup
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
REPORT = r"[a-z]{3,}[.] +[A-Z][a-z]"
q = lambda s, a=(): c.execute(s, a).fetchall()
print("EWING", q("select count(*), count(distinct document_id) from plan_sheets where text ~* 'ewingcole|campus master plan'"))
print("EWING linked", q("select l.project_id, count(*) from plan_links l join plan_sheets s using (document_id, page) where s.text ~* 'ewingcole|campus master plan' group by 1"))
ew = q("select document_id, page, text from plan_sheets where text ~* 'ewingcole|campus master plan'")
from collections import Counter
print("EWING sentences", sorted(Counter(min(len(re.findall(REPORT, t or '')),12) for d,p,t in ew).items()))
for d,p,t in ew[:200:12]: print("   ", len(re.findall(REPORT, t or '')), len((t or '').split()), (t or '')[:120].replace("\n"," "))
# prose-heavy pages without title-block words
rows = q("select document_id, page, text from plan_sheets")
hits = []
for d, p, t in rows:
    t = t or ""
    sent = len(re.findall(REPORT, t))
    tb = re.search(r"\bscale\b|\bnorth\b|sheet\s*(no\.?\s*)?\d|\blegend\b|drawn by|checked by", t, re.I)
    if sent >= 8 and not tb:
        hits.append((d, p, sent, t[:160].replace("\n", " ")))
print("PROSE no-titleblock", len(hits), "of", len(rows))
import random; random.seed(1)
for h in random.sample(hits, min(40, len(hits))): print("  ", h)
for u in ["https://www.cumrutownship.org/government/board_of_commissioners/agendas_minutes.php",
          "https://www.cumrutownship.org/government/boards_commissions/planning_commission.php",
          "https://www.cumrutownship.org/government/boards_commissions/zoning_hearing_board.php",
          "https://www.cumrutownship.org/business_development/planning_zoning/subdivision_land_development.php"]:
    try:
        r = requests.get(u, headers=H, timeout=30); s = BeautifulSoup(r.text, "html.parser"); n = 0
        print("GET", u, r.status_code)
        for a in s.find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split()); h = urljoin(r.url, a["href"])
            if re.search(r"\.pdf|document|download|/files?/|\.docx?", h, re.I):
                n += 1
                if n <= 15: print("  ", t[:60], "|", h)
        print("  docs:", n)
    except Exception as e: print("ERR", u, e)
