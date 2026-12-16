"""Probe (read-only): CivicPlus Agenda Centers that load categories on demand."""
import re, sys, requests
from urllib import robotparser
sys.path.insert(0, "collectors")
from civicplus import UA, parse_agenda_center
from bs4 import BeautifulSoup
s = requests.Session(); s.headers["User-Agent"] = UA
for base in ["https://www.roanokecountyva.gov", "https://www.newarkde.gov"]:
    r = s.get(base + "/AgendaCenter", timeout=60)
    i = r.text.find("cp-Splash"); print("SPL", base, re.sub(r"\s+", " ", r.text[max(0, i - 600):i + 900])[:1500])
    soup = BeautifulSoup(r.text, "html.parser")
    print("TXT", " ".join(soup.get_text(" ", strip=True).split())[:1200])
    rp = robotparser.RobotFileParser(); rp.parse(s.get(base + "/robots.txt", timeout=30).text.splitlines())
    u = base + "/AgendaCenter/Search/?term=&CIDs=all&startDate=&endDate=&dateRange=&dateSelector="
    print("ROB", rp.can_fetch(UA, u), rp.can_fetch(UA, base + "/AgendaCenter/UpdateCategoryList"))
    if rp.can_fetch(UA, u):
        x = s.get(u, timeout=60)
        print("SR", x.status_code, len(x.text), "ViewFile", x.text.count("/ViewFile/"), "rows", x.text.count("catAgendaRow"), "docs", len(parse_agenda_center(x.text, base)))
        for m in re.findall(r'href="([^"]*ViewFile/(?:Agenda|Minutes)/[^"]+)"', x.text)[:5]: print("SRL", m)
        j = x.text.find("ViewFile"); print("SRC", re.sub(r"\s+", " ", x.text[max(0, j - 1500):j + 200])[:1700] if j > 0 else "-")
