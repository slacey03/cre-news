"""Probe: raw html of minutes pages."""
import sys, re
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
for u in ["https://www.macungie.pa.us/council_minutes.html", "https://www.whitehalltownship.org/boc-minutes"]:
    r = PoliteSession(u).get(u); t = r.text
    soup = BeautifulSoup(t, "html.parser")
    print("U", u)
    for s in soup.find_all("script"): print("   SCRIPT", (s.get("src") or "")[:120], re.sub(r"\s+"," ",s.get_text())[:600])
    i = t.lower().find("minutes", t.lower().find("<body"))
    body = t[t.lower().find("<body"):]
    main = re.sub(r"\s+", " ", body)
    # print region after nav
    for m in re.finditer(r"(?i)(20\d\d|janu|decem|minutes)", main):
        pass
    print("   BODY", main[3000:9000])
for u in ["http://northfranklin.org/contact-north-franklin/meetings/", "https://www.catasauqua.org/165/Agendas-Minutes",
          "https://www.upperuwchlan-pa.gov/Archive.aspx?AMID=56"]:
    try:
        r = PoliteSession(u).get(u)
        soup = BeautifulSoup(r.text, "html.parser")
        print("U", u, r.status_code, len(r.text))
        for a in soup.find_all("a", href=True):
            t = " ".join(a.get_text(" ", strip=True).split())[:80]
            if re.search(r"(?i)minut|agend|\.pdf|archive|ADID|DocumentCenter|20\d\d|plan|subdiv", t + a["href"]): print("   A", t, "->", a["href"][:130])
    except Exception as e: print("U", u, "ERR", e)
