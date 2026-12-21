"""Probe: Manheim, West Brandywine, Peters, Marshall pages."""
import sys, os, re, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import PoliteSession, UA
from urllib.parse import urljoin
from bs4 import BeautifulSoup
RX=re.compile(r"agenda|minute|packet|archive|under review|land dev|plan(s|ning)? |current (projects|plans)|submitted|boards|hearing",re.I)
def links(s,u,rx=RX,n=60):
    if not s.rp.can_fetch(UA,u): print("  robots",u); return []
    r=s.get(u); sp=BeautifulSoup(r.text,"html.parser"); out=[]; seen=set()
    for a in sp.find_all("a",href=True):
        h=urljoin(r.url,a["href"].strip()).split("#")[0]; t=" ".join(a.get_text(" ",strip=True).split())
        if h in seen or not rx.search(t+" "+h): continue
        seen.add(h); out.append((t[:70],h))
    print("PG",u,r.status_code,len(out)); [print("   ",t,"->",h[:150]) for t,h in out[:n]]
    return out

s=PoliteSession("https://www.manheimtownship.org"); s.delay=6; b="https://www.manheimtownship.org"
t=s.get(b+"/Archive.aspx").text; sp=BeautifulSoup(t,"html.parser")
opts=[(o.get("value"),o.get_text(strip=True)) for o in sp.find_all("option")]; print("OPTS",opts[:60]); print("AMID",sorted(set(re.findall(r"AMID=\d+",t)))[:60])
print("TXT"," ".join(sp.get_text(" ",strip=True).split())[1200:3000])
links(s,b+"/478/Planning-Zoning",re.compile("."),90)
for v,n in opts:
    if re.search(r"planning|zoning|commissioners",n or "",re.I) and str(v).isdigit(): links(s,b+f"/Archive.aspx?AMID={v}",re.compile("ADID|ViewFile",re.I),12)
s=PoliteSession("https://www.wbrandywine.org"); s.delay=6; b="https://www.wbrandywine.org"
for u in ["/254/Land-Development-Updates","/CivicAlerts.aspx?AID=113"]: links(s,b+u,re.compile("DocumentCenter|View|\\.pdf|develop|plan",re.I),60)
r=s.get(b+"/AgendaCenter"); print("AC",len(r.text)," ".join(BeautifulSoup(r.text,"html.parser").get_text(" ",strip=True).split())[:1500])
