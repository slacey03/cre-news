"""Probe: what plan-set pages would list (read only, robots respected by PoliteSession)."""
import re, sys
from datetime import date
sys.path.insert(0, "collectors")
from civicplus import PoliteSession
import pagewatch
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

PAGES = ["https://worcestertwp.com/eye-on-development/",
         "https://www.tredyffrin.org/Projects",
         "https://newbritaintownship.org/information/subdivision-land-development-projects",
         "https://eastcoventry-pa.gov/planning-zoning",
         "https://upperuwchlan-pa.gov/182/Plans",
         "https://www.lowerprovidence.org/node/394",
         "https://www.cranberrytownship.org/610",
         "https://franconiatownship.org/details/land-development",
         "https://schuylkilltwp.org/199/Current-Projects",
         "https://newhanoverpa.gov/departments/planning/approved_plans.php",
         "https://www.netherprovidence.org/planning-commission/"]
for page in PAGES:
    try:
        host = "{0.scheme}://{0.netloc}".format(urlparse(page)); s = PoliteSession(host); r = s.get(page)
        docs = pagewatch.find_docs(r.text, page, "Planning Commission", {}, fallback_date=date.today())
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:60], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        filelike = [l for l in links if re.search(r"\.pdf|DocumentCenter/View|getattachment|download|/files/|wp-content/uploads|drive\.google|dropbox|sharefile|box\.com", l[1], re.I)]
        subpages = [l for l in links if urlparse(l[1]).netloc == urlparse(page).netloc and re.search(r"project|develop|plan|subdivision", l[1] + l[0], re.I)]
        print(f"PG {page} {r.status_code} {len(r.text)}B docs={len(docs)} filelike={len(filelike)} subpages={len(subpages)}")
        for d in docs[:12]: print("   D", d["meeting_date"], d["kind"], repr(d["title"][:60]), d["url"][:120])
        for t, u in filelike[:15]: print("   F", repr(t), u[:140])
        for t, u in subpages[:15]: print("   S", repr(t), u[:140])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:200])
