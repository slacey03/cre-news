import requests, re, time
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
seen = set()
def show(u, depth=0):
    if u in seen or len(seen) > 12: return
    seen.add(u); time.sleep(5)
    r = S.get(u, timeout=40); soup = BeautifulSoup(r.text, "html.parser")
    links = [(urljoin(u, a["href"]), a.get_text(" ", strip=True)[:70]) for a in soup.find_all("a", href=True)]
    rel = [l for l in links if re.search(r"zoning|planning|ZBA|commission|decision|hearing|development", l[0] + " " + l[1], re.I)]
    print("PAGE", u, r.status_code, "rel", len(rel))
    for l in rel[:25]: print("    ", l[0][:150], "|", l[1], "| granicus" if "granicus" in l[0] else "")
    if depth < 1:
        for l, t in rel:
            if urlparse(l).netloc.endswith("pittsburghpa.gov") and re.search(r"zoning|planning", l, re.I) and not l.endswith(".pdf"):
                show(l, depth + 1)
show("https://www.pittsburghpa.gov/City-Government/Boards-Authorities-Commissions/Agendas-Minutes")
