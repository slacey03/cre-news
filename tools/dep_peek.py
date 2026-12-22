"""Probe (read-only): scan uncollected southeast/York towns' meeting + plan pages; test CivicClerk tenants."""
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
import requests, urllib.robotparser
from civicplus import UA
class PoliteSession:
    def __init__(self, base):
        self.base=base; self.rp=urllib.robotparser.RobotFileParser()
        try:
            r=requests.get(base+"/robots.txt",timeout=20,headers={"User-Agent":UA})
            self.rp.parse(r.text.splitlines() if r.ok and "html" not in r.headers.get("content-type","") else [])
        except Exception: self.rp.parse([])
    def get(self,u):
        if not self.rp.can_fetch(UA,u): raise PermissionError("robots disallows "+u)
        return requests.get(u,timeout=25,headers={"User-Agent":UA})
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
PAGES = """https://www.abingtonpa.gov/landuse
https://www.abingtonpa.gov/184/Conditional-Use-Applications
https://www.abingtonpa.gov/380/Agendas-Minutes
https://www.cheltenhamtownship.org/agenda.aspx?id=3230&catid=26
https://www.cheltenhamtownship.org/pview.aspx?id=27304&catid=26
https://www.norristown.gov/AgendaCenter
https://www.montgomerytwp.org/board-government/agendas-minutes/
https://www.montgomerytwp.org/departments/planning-zoning-code-enforcement/
https://www.upperprovmcpa.gov/AgendaCenter
https://www.upperprovmcpa.gov/176/Planning-Zoning
https://warminstertownship.org/meeting-minutes-and-agendas/
http://warringtontownship.org/local_government/agendas_minutes.php
https://warringtontownship.org/departments/planning-development-zoning/
https://newtownpa.gov/minutes-agendas-of-newtown-township-2/
https://newtownpa.gov/boards-and-committees/planning-commission/
https://lowersouthamptontownship.org/agendas-minutes/
https://www.springgardentwp.org/meeting-minutes/
https://www.springgardentwp.org/planning-commission/
https://manchesterborough.gov/documents/meeting-minutes-agendas/
https://www.dovertownship.org/home/government/agendas-minutes/?agendas_year=
https://springettsbury.com/publicviewingaccess/
https://springettsbury.com/construction/community-development/land-development-plans/""".split()
VEND = re.compile(r"civicclerk|civicweb|granicus|municode|boarddocs|legistar|escribe|novus|laserfiche|sharepoint|dropbox|box\.com|drive\.google|ecode360|diligent|iqm2|agendaquick|portal\.", re.I)
for u in PAGES:
    b = f"{urlparse(u).scheme}://{urlparse(u).netloc}"
    try:
        r = PoliteSession(b).get(u)
        s = BeautifulSoup(r.text, "html.parser")
        links = [(" ".join(a.get_text(" ", strip=True).split())[:70], urljoin(u, a["href"])) for a in s.find_all("a", href=True)]
        pdf = [l for l in links if re.search(r"\.pdf|DocumentCenter/View|showpublisheddocument|/download/|getfile|ViewFile", l[1], re.I)]
        ven = sorted({l[1][:110] for l in links if VEND.search(l[1])})
        sub = [l for l in links if re.search(r"agenda|minute|planning|zoning|land.?dev|subdivision|project|plan", l[0], re.I) and urlparse(l[1]).netloc == urlparse(u).netloc][:25]
        print("PAGE", u, r.status_code, "pdfs", len(pdf))
        for l in pdf[:18]: print("  PDF", l)
        for l in ven[:12]: print("  VEND", l)
        for l in sub: print("  SUB", l)
    except Exception as e:
        print("PAGE", u, "ERR", str(e)[:160])
for t in "abingtonpa cheltenhampa cheltenhamtwppa montgomerytwppa warminsterpa warminstertwppa warringtonpa warringtontwppa newtownpa newtowntwppa norristownpa upperprovidencepa springettsburypa".split():
    try:
        r = PoliteSession(f"https://{t}.api.civicclerk.com").get(f"https://{t}.api.civicclerk.com/v1/Events?$filter=startDateTime ge 2026-06-01T00:00:00Z&$orderby=startDateTime desc")
        v = r.json().get("value", []) if r.status_code == 200 else []
        print("CC", t, r.status_code, len(v), sorted({e.get("categoryName") or e.get("eventName","")[:40] for e in v})[:12])
    except Exception as e:
        print("CC", t, "ERR", str(e)[:100])
