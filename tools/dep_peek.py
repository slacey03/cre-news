import sys, re, collections
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
import pagewatch
from bs4 import BeautifulSoup
from urllib.parse import urljoin
s = PoliteSession("https://www.phila.gov")
for u in ["https://www.phila.gov/documents/philadelphia-city-planning-commission-meeting-agendas-and-minutes/",
          ]:
    try:
        r = s.get(u); soup = BeautifulSoup(r.text, "html.parser")
        pdfs = [(urljoin(r.url, a["href"]), " ".join(a.get_text(" ", strip=True).split())[:90]) for a in soup.find_all("a", href=True) if re.search(r"\.pdf", a["href"], re.I)]
        docs = pagewatch.find_docs(r.text, r.url, "Planning Commission", {})
        print("PAGE", u, "->", r.url, r.status_code, len(r.text), "pdfs", len(pdfs), "dated", len(docs))
        kinds = collections.Counter(re.sub(r"\d.*", "", t)[:30] for _, t in pdfs); print("   KINDS", kinds.most_common(12))
        seen=set()
        for l in pdfs:
            if l[1] and l[0] not in seen and not re.search(r"Minutes", l[1]):
                seen.add(l[0]); print("    ", l[0][-80:], "|", l[1])
        rows = soup.select("tr")
        print("   ROWS", len(rows)); 
        for tr in rows[:0]: print("    ROW", " | ".join(" ".join(td.get_text(" ", strip=True).split())[:70] for td in tr.find_all(["td", "th"])))
    except Exception as e:
        print("PAGE", u, "ERR", e)
