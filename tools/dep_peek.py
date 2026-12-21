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

for b,u in [("https://www.manheimtownship.org","/Archive.aspx"),("https://www.swarthmorepa.org","/archive.aspx"),("https://www.peterstownship.com","/Archive.aspx"),("https://www.twp.marshall.pa.us","/Archive.aspx"),("https://www.catasauqua.org","/Archive.aspx"),("https://www.bridgewatertwp.us","/Archive.aspx"),("https://www.neshannock.org","/Archive.aspx")]:
    try:
        s=PoliteSession(b); s._retry=lambda u: s.s.get(u,timeout=40); t=s.get(b+u); sp=BeautifulSoup(t.text,"html.parser")
        print("==",b,t.status_code,"viewfile ok",s.rp.can_fetch(UA,b+"/ArchiveCenter/ViewFile/Item/3836"))
        for i,sel in enumerate(sp.find_all("select")):
            o=[(x.get("value"),x.get_text(strip=True)) for x in sel.find_all("option") if re.match(r"\d+_\d+_0_\d+$",x.get("value") or "")]
            if o:
                lab=sel.find_previous(string=lambda z: z and z.strip() and z.parent.name not in("option","script","style"))
                print("  SEL",sel.get("name"),sel.get("id"),"| LABEL",repr(lab.strip()[:80]),"|",len(o),o[:2])
        if "manheim" in b:
            print(str(sp.find_all("select")[2].parent)[:900])
            r=s.get(b+"/ArchiveCenter/ViewFile/Item/3836"); print("FILE",r.status_code,r.headers.get("content-type"),len(r.content),r.content[:8])
    except Exception as e: print("ERR",b,str(e)[:200])
s=PoliteSession("https://www.wbrandywine.org"); s.delay=6; b="https://www.wbrandywine.org"
for u in ["/254/Land-Development-Updates","/CivicAlerts.aspx?AID=113"]: links(s,b+u,re.compile("DocumentCenter|View|\\.pdf",re.I),60)
r=s.get(b+"/AgendaCenter"); print("AC",len(r.text)," ".join(BeautifulSoup(r.text,"html.parser").get_text(" ",strip=True).split())[:900])
