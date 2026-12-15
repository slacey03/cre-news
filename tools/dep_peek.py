"""Probe: test the collector's page reader on county planning commission pages (robots.txt respected). Read-only."""
import sys, collections, requests
sys.path.insert(0, "collectors")
import pagewatch as P
from civicplus import UA, PoliteSession
PAGES = {
 "carbon-county": "https://www.carboncountypa.gov/government/boards_authorities___commissions_/planning_commission.php",
 "tioga-county": "http://www.tiogacountypa.us/departments/planning-commission/planning-commission-agenda",
 "wyoming-county": "https://wyomingcountypa.gov/documents/community-planning-minutes/",
 "venango-county": "https://www.venangocountypa.gov/government/agendas/planning_commission_.php",
 "erie-county": "https://eriecountypa.gov/open-government/boards-and-authorities/planning-commission/",
 "crawford-county": "https://crawfordcountypa.net/government/planning/planning-commission/",
 "montour-county": "https://www.montourcounty.gov/departments/planning-commission/meeting-agendas",
 "monroe-county": "http://www.monroecountypa.gov/departments/planning/resources/agendas-and-minutes",
 "snyder-county": "http://www.snydercounty.org/departments/planning-commission/",
 "susquehanna-county": "http://www.susqco.com/departments/planning-and-development/meetings-and-agendas",
 "northumberland-county": "https://northumberlandcountypa.gov/public-meetings-and-agends/",
 "elk-county": "https://countyofelkpa.gov/elk-county-offices/elk-county-planning-department/planning-dept-meeting-minutes-agendas/",
 "forest-county": "https://www.co.forest.pa.us/departments/2023_meeting_information.php",
 "fulton-county": "https://www.co.fulton.pa.us/planning-commission.php",
 "beaver-county": "http://www.beavercountypa.gov/departments/planning-commission/planning-commission",
 "lawrence-county": "https://lawrencecountypa.gov/departments/planning-community-development/",
}
import urllib.robotparser
from urllib.parse import urlparse
for k, u in PAGES.items():
    try:
        h = urlparse(u).scheme + "://" + urlparse(u).netloc
        rp = urllib.robotparser.RobotFileParser(); rr = requests.get(h + "/robots.txt", headers={"User-Agent": UA}, timeout=20)
        rp.parse(rr.text.splitlines() if rr.status_code == 200 else [])
        if not rp.can_fetch(UA, u): print("T", k, "robots disallows"); continue
        r = requests.get(u, headers={"User-Agent": UA}, timeout=30)
        html = r.text if r.status_code == 200 else None
    except Exception as e:
        html = None; print("T", k, "error", str(e)[:80]); continue
    if not html: print("T", k, "no page (blocked or error)", getattr(r, "status_code", None)); continue
    docs = P.find_docs(html, u, "Planning Commission", {})
    yrs = collections.Counter(str(d.get("meeting_date") or "")[:4] for d in docs)
    print(f"T {k:22s} {len(docs):3d} docs {dict(sorted(yrs.items(), reverse=True)[:3])}")
    for d in sorted(docs, key=lambda d: str(d.get('meeting_date')), reverse=True)[:3]: print("T    ", d.get("meeting_date"), "|", (d.get("title") or "")[:70], "|", (d.get("url") or "")[-60:])
