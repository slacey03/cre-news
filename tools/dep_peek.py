"""Probe: portal slug, Pine page, Swarthmore, Brecknock links."""
import sys, os, re, time, requests
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import PoliteSession
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import pagewatch as W
s=PoliteSession("https://www.smiddleton.com"); r=s.get("https://www.smiddleton.com/2147/Agendas-Minutes"); print("SM",r.url,[h.headers.get("location") for h in r.history], r.text[:300].replace("\n"," "))
def show(base,u,rx):
    s=PoliteSession(base); r=s.get(base+u); sp=BeautifulSoup(r.text,"html.parser"); print("===",base+u,r.url,r.status_code,len(r.text)); seen=set()
    for a in sp.find_all("a",href=True):
        h=urljoin(r.url,a["href"].strip()); t=" ".join(a.get_text(" ",strip=True).split())
        if h in seen: continue
        seen.add(h)
        if re.search(rx,h+t,re.I): print("  ",t[:80],"->",h[:170])
    print("  PARSED",[(d["meeting_date"],d["title"][:40]) for d in W.find_docs(r.text,r.url,"X",{})][:12])
show("https://www.twp.pine.pa.us","/129/Agendas-Minutes",r"agenda|minute|portal|civic|packet|video|20\d\d")
show("https://www.swarthmorepa.org","/2231/Borough-Council-Meetings",r"agenda|minute|portal|civic|packet|archive")
show("https://www.brecknocktownship.us","/",r"agenda|minute|meeting|packet")
show("https://northheidelbergtwp.org","/board-of-supervisors-agenda/",r"agenda|minute|\.pdf")
show("https://www.lehmantownship.com","/meetings/",r"2026")
show("https://grovecityonline.com","/documents/",r"2026")
