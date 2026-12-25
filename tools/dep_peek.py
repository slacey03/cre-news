"""Probe: candidate plan pages (read only)."""
import re, sys
sys.path.insert(0, "collectors")
from civicplus import PoliteSession, UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
for page in ["https://www.pittsburghpa.gov/Business-Development/City-Planning/Development-Review",
             "https://monroetwp.net/departments/planning_commission/pending_subdivision.php",
             "https://narberthpa.gov/departments/building_and_zoning/subdivision_land_development_projects.php"]:
    host = "/".join(page.split("/")[:3]); s = PoliteSession(host)
    print("PG", page, s.rp.can_fetch(UA, page))
    r = s.get(page); soup = BeautifulSoup(r.text, "html.parser")
    main = soup.find("main") or soup
    print("   TEXT", main.get_text(" ", strip=True)[:700])
    for a in main.find_all("a", href=True)[:90]:
        u = urljoin(page, a["href"])
        if urlparse(u).netloc in host and not re.search(r"#|mailto|tel:", u): print("   A", repr(a.get_text(" ", strip=True)[:60]), u[:150])
