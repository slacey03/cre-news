"""Probe (read only): town page checks."""
import re, sys
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
import pagewatch
from bs4 import BeautifulSoup
from urllib.parse import urljoin
for page, board in [("http://northfranklin.org/contact-north-franklin/meetings/", "Township Meetings"),
                    ("https://northfranklin.org/contact-north-franklin/meetings/", "Township Meetings"),
                    ("https://tinicumtownship.org/2026-planning-commission-meeting-agendas-minutes-2/", "Planning Commission"),
                    ("https://tinicumtownship.org/2025-planning-commission-meeting-agendas-minutes/", "Planning Commission"),
                    ("https://tinicumtownship.org/2026-board-of-supervisor-meeting-agendas-minutes/", "Board of Supervisors")]:
    try:
        host = "/".join(page.split("/")[:3]); s = PoliteSession(host); r = s.get(page)
        print("PG", page, r.status_code, r.url, len(r.text))
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:60], urljoin(r.url, a["href"])) for a in soup.find_all("a", href=True)]
        for t, u in [l for l in links if re.search(r"minute|agenda|meeting|\.pdf|planning|20(25|26)", l[0] + l[1], re.I)][:30]: print("   ", repr(t), u[:150])
        docs = pagewatch.find_docs(r.text, r.url, board)
        print("  FIND", len(docs)); [print("   D", str(d)[:200]) for d in list(docs)[:8]]
    except Exception as e:
        print("PG", page, "ERR", str(e)[:200])
