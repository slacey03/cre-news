"""Probe (read only): Upper Uwchlan land development archive."""
import re, sys
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
from bs4 import BeautifulSoup
s = PoliteSession("https://www.upperuwchlan-pa.gov")
for page in ["https://www.upperuwchlan-pa.gov/Archive.aspx?AMID=56", "https://www.upperuwchlan-pa.gov/Archive.aspx"]:
    r = s.get(page); soup = BeautifulSoup(r.text, "html.parser")
    print("PG", page, r.status_code, len(r.text))
    for sel in soup.find_all("select"):
        head = sel.find_previous("label"); print(" SEL", sel.get("id"), repr(head.get_text(" ", strip=True) if head else ""), len(sel.find_all("option")))
        if "56" in (sel.get("id") or ""):
            for o in sel.find_all("option")[:60]: print("   O", o.get("value"), repr(o.get_text(" ", strip=True)[:100]))
    for a in soup.find_all("a", href=re.compile(r"ArchiveCenter/ViewFile|ADID=|AMID=56", re.I))[:60]:
        print("   A", repr(a.get_text(" ", strip=True)[:90]), a["href"][:120])
    for t in soup.select("span.archive, .archiveDate, td")[:0]: pass
