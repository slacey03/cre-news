"""Probe (read-only): Adams County PA planning pages."""
import sys, re, requests, urllib.robotparser
sys.path.insert(0, "collectors")
import pagewatch as P
from civicplus import UA
from bs4 import BeautifulSoup
s = requests.Session(); s.headers["User-Agent"] = UA
for host in ["https://www.adamscountypa.gov", "https://www.adamscounty.us"]:
    try:
        r = s.get(host + "/robots.txt", timeout=30); print("R", host, r.status_code, r.text[:400].replace("\n", " | "))
        r = s.get(host + "/", timeout=30); print("H", host, r.status_code, len(r.text))
        soup = BeautifulSoup(r.text, "html.parser")
        for a in soup.find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split())
            if re.search(r"plan|develop|subdivi|agenda|meeting", t + a["href"], re.I): print("L", t[:60], "|", a["href"][:140])
    except Exception as e: print("E", host, str(e)[:120])
