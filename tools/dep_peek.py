"""Probe: agenda pages of three towns + Benner."""
import sys, os, re, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import PoliteSession
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import pagewatch as W
for base,u in [("https://www.twp.pine.pa.us","/379/Agendas-Minutes"),("https://www.northstrabanetwp.com","/158/Agendas-Minutes"),("https://www.northstrabanetwp.com","/183/Planning-Commission"),("https://www.smiddleton.com","/2147/Agendas-Minutes"),("https://www.smiddleton.com","/2301/Planning"),("https://bennertownship.org","/resources/meetings-events/")]:
    s=PoliteSession(base); r=s.get(base+u); sp=BeautifulSoup(r.text,"html.parser")
    print("===",base+u,r.status_code,len(r.text))
    seen=set()
    for a in sp.find_all("a",href=True):
        h=urljoin(base+u,a["href"].strip()); t=" ".join(a.get_text(" ",strip=True).split())
        if h in seen: continue
        seen.add(h)
        if re.search(r"agenda|minute|meeting|packet|archive|document|pdf|download|civicweb|municode|boarddocs|granicus|laserfiche|video",h+t,re.I): print("  ",t[:70],"->",h[:170])
    for f in sp.find_all("iframe"): print("  IFRAME",(f.get("src") or "")[:200])
    m=sp.find(id=re.compile("moduleContent|page",re.I)); print("  TXT"," ".join((m or sp).get_text(" ",strip=True).split())[:500])
    if "benner" in base: print("  PARSED",[(d["meeting_date"],d["title"]) for d in W.find_docs(r.text,base+u,"PC",{})])
rs=PoliteSession("https://ecode360.com"); print("ECODE robots", rs.s.get("https://ecode360.com/robots.txt").text[:1500])
for u in ["https://ecode360.com/documents/pub/PE1662/Agendas/","https://ecode360.com/HA2589/documents/Agendas"]:
    print(u, rs.rp.can_fetch("ZoningTrack/0.1",u))
    if rs.rp.can_fetch("ZoningTrack/0.1",u):
        r=rs.s.get(u,timeout=60); print(r.status_code,len(r.text),re.sub(r"\s+"," ",BeautifulSoup(r.text,"html.parser").get_text(" "))[:600]); print([a["href"] for a in BeautifulSoup(r.text,"html.parser").find_all("a",href=True)][:60]); time.sleep(5)
