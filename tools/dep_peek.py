"""Probe: links on pages of towns that list 0 documents. Read-only."""
import re, requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
def mask(s): return re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "<email>", str(s))
H = {"User-Agent": "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"}
KW = re.compile(r"agenda|minute|planning|zoning|supervisor|council|meeting|download|\.pdf|document|edocman|archive|calendar", re.I)
for u in ["https://www.eastearltwp.org/index.php?option=com_edocman&view=category&id=1&Itemid=1087",
          "https://northcoventrytownship.com/meeting-minutes/", "https://northcoventrytownship.com/",
          "http://twp.south-lebanon.pa.us/1033/Board-of-Supervisors", "http://twp.south-lebanon.pa.us/AgendaCenter",
          "https://www.lockhavenpa.gov/government/city-council/agenda-minutes",
          "https://www.dicksoncityborough.org/en-US",
          "https://statecollegepa.portal.civicclerk.com/"]:
    try:
        r = requests.get(u, headers=H, timeout=40); s = BeautifulSoup(r.text, "html.parser")
        print("PAGE", u, r.status_code, len(r.text), "final:", r.url)
        seen = set()
        for a in s.find_all("a", href=True):
            h = urljoin(r.url, a["href"]); t = a.get_text(" ", strip=True)[:60]
            if h in seen or not KW.search(h + " " + t): continue
            seen.add(h); print("   ", mask(t), "|", h[:160])
            if len(seen) > 45: break
        print("  IFR", [f.get("src") for f in s.find_all("iframe")][:4], "| scripts:", [x.get("src") for x in s.find_all("script") if x.get("src") and not re.search("jquery|google|bootstrap", x.get("src"))][:5])
    except Exception as e: print("FAIL", u, str(e)[:150])
