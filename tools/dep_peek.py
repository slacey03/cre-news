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
for b in ["https://www.manheimtownship.org","https://www.wbrandywine.org"]:
    try:
        s=PoliteSession(b); s.delay=6; print("==",b,"archive ok",s.rp.can_fetch(UA,b+"/Archive.aspx"),"cal ok",s.rp.can_fetch(UA,b+"/Calendar.aspx?EID=1"),"doccenter",s.rp.can_fetch(UA,b+"/DocumentCenter/View/1"),"idx",s.rp.can_fetch(UA,b+"/DocumentCenter/Index/1"))
        L=links(s,b+"/",n=50); links(s,b+"/Archive.aspx",re.compile("AMID|ADID"),40)
        for t,h in [x for x in L if re.search(r"agenda|minutes|under review|planning.?commission|land.?dev",x[0]+x[1],re.I) and x[1].startswith(b)][:6]: links(s,h,n=40)
    except Exception as e: print("ERR",b,str(e)[:200])
