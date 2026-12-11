import sys, re, time
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
import pagewatch
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = PoliteSession("https://www.pittsburghpa.gov")
for u in ["https://www.pittsburghpa.gov/Business-Development/City-Planning/City-Planning-Meetings", "https://pittsburghpa.gov/dcp/upcoming",
          "https://www.pittsburghpa.gov/Business-Development/City-Planning/Zoning-Board-of-Adjustment",
          "https://www.pittsburghpa.gov/Business-Development/City-Planning/Planning-Commission"]:
    try:
        r = s.get(u); soup = BeautifulSoup(r.text, "html.parser")
        pdfs = [(urljoin(r.url, a["href"]), a.get_text(" ", strip=True)[:60]) for a in soup.find_all("a", href=True) if ".pdf" in a["href"].lower() or "/files/assets/" in a["href"]]
        docs = pagewatch.find_docs(r.text, r.url, None, {"default": "Zoning Board"})
        print("PAGE", u, "->", r.url, r.status_code, len(r.text), "pdfs", len(pdfs), "dated", len(docs), "newest", sorted(d["meeting_date"] for d in docs)[-3:] if docs else None)
        for l in pdfs[:12]: print("    ", l[0][:150], "|", l[1])
        sub = [(urljoin(r.url, a["href"]), a.get_text(" ", strip=True)[:50]) for a in soup.find_all("a", href=True) if re.search(r"zoning|planning|commission|zba|hearing|agenda|archive", a["href"] + a.get_text(), re.I)]
        for l in sub[:12]: print("    SUB", l[0][:140], "|", l[1])
    except Exception as e:
        print("PAGE", u, "ERR", e)
