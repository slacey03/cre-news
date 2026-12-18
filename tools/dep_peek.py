"""Probe (read-only): list document links on specific Lehigh Valley agenda pages."""
import re, requests
from urllib.parse import urljoin
from urllib import robotparser
from bs4 import BeautifulSoup
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
PAGES = ["https://www.fountainhill.org/government/council-minutes/", "https://www.fountainhill.org/government/planning-zoning/",
 "https://www.heidelberglehigh.org/supervisors", "https://www.heidelberglehigh.org/planning", "https://www.heidelberglehigh.org/",
 "https://www.salisburylehighpa.gov/page/board-of-commissioners", "https://www.salisburylehighpa.gov/page/planning-commission", "https://www.salisburylehighpa.gov/page/zoning-hearing-board",
 "https://bathborough.org/government/meetings-agendas-minutes/", "https://penargylborough.com/forms-documents/agendas-minutes/",
 "https://www.tatamypa.com/planzone.html", "https://walnutportpa.org/meeting-minutes/", "https://windgap-pa.gov/agenda-and-minutes/",
 "https://windgap-pa.gov/planning-zoning/", "https://www.bethlehemtownship.org/boc-minutes", "https://www.bethlehemtownship.org/index?scrollto=agendas",
 "https://eastbangorborough.org/", "https://www.palmertwp.com/bos.html", "https://northamptonborough.org/", "https://www.rosetoborough.org/"]
s = requests.Session(); s.headers["User-Agent"] = UA
for p in PAGES:
    try:
        r = s.get(p, timeout=25)
    except Exception as e:
        print("T ==", p, "ERR", type(e).__name__); continue
    soup = BeautifulSoup(r.text, "html.parser")
    links = []
    for a in soup.find_all("a", href=True):
        u = urljoin(r.url, a["href"]); t = " ".join(a.get_text(" ", strip=True).split())[:60]
        if re.search(r"\.pdf|\.docx?|uploads|download|/document|DocumentCenter|file|drive\.google|/media/", u, re.I):
            links.append((t, u[-110:]))
    print("T ==", p, r.status_code, "doc links:", len(links), "| page words:", " ".join(soup.get_text(" ").split())[:0])
    for t, u in links[:9]:
        print("T     ", repr(t), "→", u)
    if not links:
        print("T      (no doc links) iframes:", [f.get("src", "")[:90] for f in soup.find_all("iframe")][:3],
              "| links w/ agenda|minutes:", [ (a.get_text(' ',strip=True)[:30], a['href'][:80]) for a in soup.find_all('a', href=True) if re.search('agenda|minute|meeting', a['href']+a.get_text(), re.I)][:6])
