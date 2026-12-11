import requests, re, json
from bs4 import BeautifulSoup
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
for u in ["https://boardwalkai.com/development/pennsylvania/allentown/", "https://boardwalkai.com/development/pennsylvania/chester/"]:
    r = S.get(u, timeout=30); soup = BeautifulSoup(r.text, "html.parser")
    print("PAGE", u, r.status_code, len(r.text))
    txt = re.sub(r"\s+", " ", soup.get_text(" "))
    print("   TEXT", txt[:3500])
    for s in soup.find_all("script", type="application/ld+json")[:3]:
        print("   LD", s.get_text()[:1500])
    print("   NEXT", "__NEXT_DATA__" in r.text, "projects/" in r.text, r.text.count("/projects/"))
    import time; time.sleep(5)
