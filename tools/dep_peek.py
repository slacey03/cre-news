"""Probe: Delaware County planning agendas moved (read only)."""
import re, sys, urllib.robotparser
sys.path.insert(0, "collectors")
from civicplus import PoliteSession, UA
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = PoliteSession("https://delcopa.gov")
r = s.get("https://delcopa.gov/robots.txt") if False else None
import requests
rt = requests.get("https://delcopa.gov/robots.txt", headers={"User-Agent": UA}, timeout=30).text
print("ROBOTS", rt[:3000])
for page in ["https://delcopa.gov/planning-department/planning-commission-agendas"]:
    try:
        r = s.get(page); soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:90], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        print("PG", page, r.status_code, len(links))
        for t, u in [l for l in links if re.search(r"\.pdf|agenda", l[0] + l[1], re.I)][:80]: print("   ", repr(t), u[:170])
    except Exception as e: print("PG", page, "ERR", str(e)[:200])
