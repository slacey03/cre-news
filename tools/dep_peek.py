"""Probe: what plan-set pages would list (read only, robots respected by PoliteSession)."""
import re, sys
from datetime import date
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
import pagewatch
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

PAGES = ["https://eastcoventry-pa.gov/index.asp?SEC=70F10836-198C-464F-9DBE-30D904CB45D6",
         "https://newhanoverpa.gov/departments/planning/approved_plans.php",
         "https://newhanoverpa.gov/departments/planning/active_plans.php"]
for page in PAGES:
    try:
        host = "{0.scheme}://{0.netloc}".format(urlparse(page)); s = PoliteSession(host); r = s.get(page)
        docs = pagewatch.find_docs(r.text, page, "Planning Commission", {"match": r"plan|review|waiver|resolution|approv|sketch|site|subdivision|land"}, fallback_date=date.today())
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:60], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        filelike = [l for l in links if re.search(r"\.pdf|DocumentCenter/View|getattachment|download|/files/|wp-content/uploads|drive\.google|dropbox|sharefile|box\.com", l[1], re.I)]
        subpages = [l for l in links if urlparse(l[1]).netloc == urlparse(page).netloc and re.search(r"project|develop|plan|subdivision", l[1] + l[0], re.I)]
        print(f"PG {page} {r.status_code} {len(r.text)}B docs={len(docs)} filelike={len(filelike)} subpages={len(subpages)}")
        for d in docs[:60]: print("   D", d["meeting_date"], d["kind"], repr(d["title"][:60]), d["url"][:120])
        for t, u in filelike[:40]: print("   F", repr(t), u[:140])
        for t, u in subpages[:0]: print("   S", repr(t), u[:140])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:200])
