"""Probe (read only): archive centers / planning pages."""
import re, requests
from bs4 import BeautifulSoup
UA = "Mozilla/5.0 (compatible; ZoningTrackBot/1.0; +https://zoningtrack.com)"
s = requests.Session(); s.headers["User-Agent"] = UA
for u in ["https://www.kennett.pa.us/Archive.aspx", "https://www.ebrandywine.org/Archive.aspx", "https://lowernazareth.com/departments/planning_zoning_permitting/planning.php"]:
    try:
        r = s.get(u, timeout=40); print("PAGE", u, r.status_code, len(r.text))
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            h = a["href"]; t = a.get_text(" ", strip=True)[:90]
            if re.search(r"AMID=|ADID=|\.pdf|uploads|plan|develop", h + " " + t, re.I): print(" A", h, "|", t)
        for sel in soup.find_all("select"):
            lab = sel.find_previous("label"); print(" SEL", sel.get("id"), lab.get_text(" ", strip=True) if lab else "", len(sel.find_all("option")))
    except Exception as e: print("ERR", u, e)
