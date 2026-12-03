"""Read-only: why Muhlenberg (Berks) lists no CivicPlus documents."""
import requests, re
UA = "ZoningTrackBot/1.0 (+https://zoningtrack.com; hello@zoningtrack.com)"
for u in ["https://www.muhlenbergtwp.com/robots.txt", "https://www.muhlenbergtwp.com/", "https://www.muhlenbergtwp.com/AgendaCenter"]:
    try:
        r = requests.get(u, headers={"User-Agent": UA}, timeout=40)
        links = re.findall(r'href="([^"]*(?:Agenda|agenda|Minutes|minutes|DocumentCenter)[^"]*)"', r.text)[:8]
        print("MUH", u, r.status_code, r.url[:70], len(r.text), "|", links)
    except Exception as e:
        print("MUH", u, "ERR", str(e)[:120])
