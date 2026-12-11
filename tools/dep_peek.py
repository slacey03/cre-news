import requests, re
from bs4 import BeautifulSoup
from urllib.parse import urljoin
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
r = S.get("https://boardwalkai.com/robots.txt", timeout=30)
print("ROBOTS", r.status_code); print(r.text[:3000])
for u in ["https://boardwalkai.com/development/", "https://boardwalkai.com/development/pennsylvania/"]:
    try:
        r = S.get(u, timeout=30); soup = BeautifulSoup(r.text, "html.parser")
        print("PAGE", u, r.status_code, len(r.text), soup.title.get_text(strip=True) if soup.title else "")
        links = [(urljoin(u, a["href"]), a.get_text(" ", strip=True)[:50]) for a in soup.find_all("a", href=True)]
        pa = [l for l in links if re.search(r"pennsylvania|/pa[/-]", l[0], re.I)]
        print("   links", len(links), "pa-ish", len(pa))
        for l in pa[:25]: print("   ", l)
        print("   TEXT", re.sub(r"\s+", " ", soup.get_text(" "))[:800])
    except Exception as e:
        print("PAGE", u, "ERR", e)
