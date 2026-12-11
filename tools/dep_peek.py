import sys, os, re
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse
URLS = """http://www.caernarvon.org/government/board_of_supervisors/meeting_minutes.php
https://www.robesontownship.com/meeting-minutes-agendas
https://www.catasauqua.org/165/Agendas-Minutes
https://www.catasauqua.org/AgendaCenter
https://westreadingborough.com/borough-council/borough-council-meeting-agendas/
https://westreadingborough.com/planning-commission/planning-commission-meeting-minutes/
https://westreadingborough.com/
https://www.lowermac.org/
https://lowermac.org/
https://www.lowermac.com/
https://www.lowermacungie.org/
https://lowermacungie.org/
https://www.lowermacungietownship.org/""".split()
sess = {}
for u in URLS:
    host = urlparse(u).scheme + "://" + urlparse(u).netloc
    try:
        s = sess.setdefault(host, PoliteSession(host))
        r = s.get(u)
        soup = BeautifulSoup(r.text, "html.parser")
        b = soup.find("base", href=True)
        links = [(urljoin(u, a["href"]), " ".join(a.get_text(" ", strip=True).split())[:60]) for a in soup.find_all("a", href=True)]
        docs = [l for l in links if re.search(r"\.pdf|\.docx?|/DocumentCenter/|/AgendaCenter/ViewFile|cdn-website|/files/", l[0], re.I)]
        t = re.search(r"<title[^>]*>(.*?)</title>", r.text, re.I | re.S)
        print("URL", u, "->", r.url, r.status_code, len(r.text), "base", b["href"] if b else None, "title", (t.group(1).strip()[:60] if t else ""), "docs", len(docs))
        for l in docs[:14]: print("   ", l[0][:150], "|", l[1])
        if not docs:
            for l in [l for l in links if urlparse(l[0]).netloc.endswith(urlparse(u).netloc.replace("www.", ""))][:40]: print("   L", l[0][:120], "|", l[1])
    except Exception as e:
        print("URL", u, "ERR", str(e)[:160])
