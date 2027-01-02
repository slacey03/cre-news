"""Probe: Lancaster plan review + agenda center; Chester plan review."""
import re, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
H = {"User-Agent": "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"}
for u in ["https://lancastercountyplanning.org/101/Plan-Review", "https://lancastercountyplanning.org/agendacenter",
          "https://www.chescoplanning.org/PlanReview/Introduction.cfm", "https://www.chescoplanning.org/PlanReview/"]:
    try:
        r = requests.get(u, headers=H, timeout=30)
        print("GET", u, r.status_code, len(r.text))
        s = BeautifulSoup(r.text, "html.parser")
        main = s.find(id=re.compile("content|main", re.I)) or s.body
        print("   TXT", main.get_text(" ", strip=True)[:700])
        seen = set()
        for a in main.find_all("a", href=True):
            h = urljoin(u, a["href"]); t = a.get_text(" ", strip=True)
            if h in seen: continue
            seen.add(h)
            if re.search(r"ViewFile|DocumentCenter|\.pdf|review|plan|agenda|packet|PreviousVersions|_\d{8}", h + t, re.I): print("   A", t[:60], "|", h[:130])
    except Exception as e:
        print("ERR", u, str(e)[:150])
