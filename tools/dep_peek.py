"""Probe: candidate plan pages, links."""
import re, requests
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
pages = ["https://www.hampdentownship.us/government/planning_commission/current_plans_and_proposed_text_amendments.php",
         "https://eastlampetertownship.org/departments/buildingzoning/planning-projects/",
         "https://www.mtjoytwp.org/2843mtpleasant/",
         "https://www.coatesville.org/economic-development/",
         "https://uppersalfordtownship.com/current-projects/",
         "https://pocopson.org/zoning-applications-and-decisions/",
         "https://www.pittsburghpa.gov/Business-Development/City-Planning/Development-Review"]
for u in pages:
    try:
        r = requests.get(u, headers=H, timeout=30)
        s = BeautifulSoup(r.text, "html.parser")
        main = s.find("main") or s.find(id=re.compile("content|main", re.I)) or s
        print("PAGE", u, r.status_code)
        seen = set()
        for a in main.find_all("a", href=True):
            h = urljoin(r.url, a["href"]).split("#")[0]; t = " ".join(a.get_text(" ", strip=True).split())
            if h in seen or not t or urlparse(h).netloc.replace("www.","") != urlparse(r.url).netloc.replace("www.",""): continue
            seen.add(h)
            print("  A", t[:60], "|", h[-110:])
            if len(seen) > 45: break
    except Exception as e: print("ERR", u, e)
