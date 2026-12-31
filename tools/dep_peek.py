"""Probe: Mount Joy Twp + Hampden find_docs."""
import re, sys, requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
sys.path.insert(0, "collectors")
import pagewatch as pw
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
r = requests.get("https://www.mtjoytwp.org/robots.txt", headers=H, timeout=30); print("ROBOTS", r.status_code, r.text[:500])
for u in ["https://www.mtjoytwp.org/", "https://www.mtjoytwp.org/category/development/"]:
    r = requests.get(u, headers=H, timeout=30); s = BeautifulSoup(r.text, "html.parser"); seen=set()
    print("PAGE", u, r.status_code)
    for a in s.find_all("a", href=True):
        h = urljoin(r.url, a["href"]).split("#")[0]; t = " ".join(a.get_text(" ", strip=True).split())
        if h in seen or "mtjoytwp.org" not in h: continue
        seen.add(h)
        if re.search(r"agenda|minute|meeting|planning|zoning|supervisor|board|develop|project|plan|category|events", h + t, re.I): print("  A", t[:60], "|", h)
HP = "https://www.hampdentownship.us/government/planning_commission/current_plans_and_proposed_text_amendments.php"
opts = {"undated": True, "keep": True, "row": True, "row_chars": 200,
        "match": r"^(?!.*(cover l|amendment|ordinance|application\.pdf|request|chapter 22|exhibit 10)).*(site|plan|layout|grading|proposed development|rendering|sketch|subdivision|existing conditions|presentation)"}
r = requests.get(HP, headers=H, timeout=30)
docs = pw.find_docs(r.text, HP, "Planning Commission", opts)
print("HAMPDEN", len(docs))
for d in docs: print("  D", d["meeting_date"], d["kind"], d["title"][:110])
