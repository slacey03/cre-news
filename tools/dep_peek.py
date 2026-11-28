"""County planning probe: for candidate county sites, does /AgendaCenter exist (CivicPlus) and which boards does it list;
and list PDF links on Chester's and Delaware's planning report pages."""
import re, sys, requests
sys.path.insert(0, "collectors")
from civicplus import PoliteSession, parse_agenda_center
from bs4 import BeautifulSoup
from urllib.parse import urljoin
for base in ["https://lancastercountyplanning.org", "https://www.cumberlandcountypa.gov", "https://www.ycpc.org",
             "https://www.montgomerycountypa.gov", "https://www.buckscounty.gov", "https://www.dauphincounty.gov",
             "https://www.alleghenycounty.us", "https://www.chescoplanning.org", "https://www.westmorelandcountypa.gov",
             "https://www.luzernecounty.org", "https://www.lackawannacounty.org", "https://www.lebanoncountypa.gov",
             "https://www.franklincountypa.gov", "https://www.centrecountypa.gov", "https://www.butlercountypa.gov"]:
    try:
        s = PoliteSession(base); r = s.get(base + "/AgendaCenter")
        docs = parse_agenda_center(r.text, base) if r.ok else []
        boards = {}
        for d in docs: boards.setdefault(d["board"], []).append(d["meeting_date"])
        print("AC", base, r.status_code, len(docs), "docs;", {b: (len(v), max(v)) for b, v in boards.items() if re.search("plan|zon|develop|subdiv", b, re.I)})
    except Exception as e:
        print("AC", base, "ERR", str(e)[:120])
for page in ["https://www.chescoplanning.org/PlanReview/PlanReview.cfm", "https://www.chescoplanning.org/PlanReview/",
             "https://www.chescoplanning.org/AboutUs/BoardPackets.cfm", "https://delcopa.gov/planning/about/planningcommission.html",
             "https://delcopa.gov/meetings", "https://www.cumberlandcountypa.gov/4891/SubdivisionLand-Development-Comments-Pla"]:
    try:
        s = PoliteSession(page.split("/", 3)[0] + "//" + page.split("/")[2]); r = s.get(page)
        soup = BeautifulSoup(r.text, "html.parser")
        links = [(a.get_text(" ", strip=True)[:60], urljoin(page, a["href"])) for a in soup.find_all("a", href=True)]
        hits = [l for l in links if re.search(r"\.pdf|report|agenda|packet|DocumentCenter", l[1] + l[0], re.I) and re.search(r"202[56]|report|agenda|activity|packet", l[0] + l[1], re.I)]
        print("PG", page, r.status_code, len(links), "links;", len(hits), "hits")
        for t, u in hits[:14]: print("     ", repr(t), u[:150])
    except Exception as e:
        print("PG", page, "ERR", str(e)[:120])
