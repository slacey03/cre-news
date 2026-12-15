"""Probe (read-only): Adams County PA planning pages, level 2."""
import sys, re, requests
sys.path.insert(0, "collectors")
import pagewatch as P
from civicplus import UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = requests.Session(); s.headers["User-Agent"] = UA
H = "https://www.adamscountypa.gov"
seen = set()
def show(u, depth):
    if u in seen or depth > 1: return
    seen.add(u)
    try: r = s.get(u, timeout=40)
    except Exception as e: print("E", u, str(e)[:100]); return
    print("PAGE", u, r.status_code, len(r.text))
    soup = BeautifulSoup(r.text, "html.parser")
    docs = P.find_docs(r.text, u, "Planning Commission", {})
    print("DOCS", len(docs), [ (str(d['meeting_date']), d['title'][:50]) for d in sorted(docs, key=lambda d: str(d['meeting_date']), reverse=True)[:6]])
    for a in soup.find_all("a", href=True):
        t = " ".join(a.get_text(" ", strip=True).split()); h = urljoin(u, a["href"])
        if re.search(r"planning|subdivi|review|agenda|minutes|land.?dev|\.pdf", t + " " + h, re.I) and "adamscountypa.gov" in h:
            print("L", depth, t[:60], "|", h[len(H):][:150])
            if re.search(r"officeofplanning|pccalendar|planning-commission|subdivi|review", h, re.I) and not h.lower().endswith(".pdf"): show(h, depth + 1)
for u in [H + "/departments/officeofplanninganddevelopment", H + "/departments/commissioners/adams-county-calendar/pccalendar/december-21-adams-county-planning-commission"]:
    show(u, 0)
