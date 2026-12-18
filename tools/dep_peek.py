"""Probe: list document links on candidate plans-under-review pages (read only)."""
import re, sys
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
PAGES = ["https://www.cranberrytownship.org/610", "https://upperuwchlan-pa.gov/182/Plans",
         "https://uatwp.org/departments/community_development/development_projects.php",
         "https://www.plumstead.org/plan-development.html", "https://www.calntownship.org/planning-commission.html",
         "https://www.cranberrytownship.org/814/Planning-Development"]
for page in PAGES:
    try:
        host = "/".join(page.split("/")[:3]); s = PoliteSession(host); r = s.get(page)
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:80], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        print("PG", page, r.status_code, len(links), "links")
        rx = r"\.pdf|DocumentCenter/View|/uploads/|plan|subdivision|development|sketch|project"
        for t, u in [l for l in links if re.search(rx, l[0] + l[1], re.I)][:60]: print("   ", repr(t), u[:170])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:150])
