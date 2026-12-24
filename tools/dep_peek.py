"""Probe: county plan-review pages (read only)."""
import re, sys
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin
PAGES = ["https://www.adamscountypa.gov/departments/officeofplanninganddevelopment/sldplanssubmitted",
         "https://delcopa.gov/planning/developmentreview",
         "https://mifflincountypa.gov/planning/subdivision-plan-submission"]
for page in PAGES:
    try:
        host = "/".join(page.split("/")[:3]); s = PoliteSession(host); r = s.get(page)
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:90], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        print("PG", page, r.status_code, len(r.text), len(links), "links")
        main = soup.find("main") or soup
        print("   TEXT", main.get_text(" ", strip=True)[:1500])
        rx = r"\.pdf|getmedia|plan|review|subdiv|land"
        for t, u in [l for l in links if re.search(rx, l[0] + l[1], re.I)][:80]: print("   ", repr(t), u[:170])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:150])
