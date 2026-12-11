import requests, re, time
from bs4 import BeautifulSoup
from urllib.parse import urljoin
S = requests.Session(); S.headers["User-Agent"] = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
for u in ["https://pittsburgh.granicus.com/robots.txt", "https://www.pittsburghpa.gov/robots.txt"]:
    try: r = S.get(u, timeout=30); print("ROBOTS", u, r.status_code, r.text[:500].replace("\n", " | "))
    except Exception as e: print("ROBOTS", u, "ERR", e)
for u in ["https://pittsburgh.granicus.com/ViewPublisher.php?view_id=6", "https://pittsburgh.granicus.com/ViewPublisher.php?view_id=2",
          "https://www.pittsburghpa.gov/City-Government/City-Departments/Department-of-City-Planning/Zoning-Board-of-Adjustment",
          "https://www.pittsburghpa.gov/City-Government/City-Departments/Department-of-City-Planning/Planning-Commission"]:
    try:
        time.sleep(5); r = S.get(u, timeout=40); soup = BeautifulSoup(r.text, "html.parser")
        t = soup.title.get_text(strip=True) if soup.title else ""
        bodies = sorted(set(re.findall(r"(Zoning Board[^<]{0,40}|Planning Commission[^<]{0,40}|City Council[^<]{0,30})", r.text)))[:10]
        links = [(urljoin(u, a["href"]), a.get_text(" ", strip=True)[:60]) for a in soup.find_all("a", href=True)]
        docs = [l for l in links if re.search(r"AgendaViewer|MinutesViewer|\.pdf|agenda|decision|hearing|briefing", l[0] + " " + l[1], re.I)]
        print("PAGE", u, r.status_code, len(r.text), t[:70], "| bodies", bodies, "| doclinks", len(docs))
        for l in docs[:15]: print("    ", l[0][:150], "|", l[1])
    except Exception as e:
        print("PAGE", u, "ERR", e)
