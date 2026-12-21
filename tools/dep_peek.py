"""Probe: pages where towns post current development plans."""
import sys, os, re, json
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); sys.path.insert(0,os.path.join(H,"..","collectors"))
from state_portals import quick
from pagewatch import BOT_CHECK
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
T=json.load(open(H+"/_t.json")); USED=set(json.load(open(H+"/_u.json")))
A=re.compile(r"under review|pending (plan|project|appl|develop|land)|(current|active|ongoing|proposed|recent|upcoming|major|new) (land )?(develop|subdivision|zoning appl|plan submi)|(land )?development (project|update|activit|proposal|plan|submission|application|tracker|news)|subdivisions? (and|&) land development (project|plan|appl|submi)|plan submissions?|submitted plans|project plans|conditional use (hearing|appl)|data center",re.I)
NO=re.compile(r"ordinance|checklist|procedure|\bfee|economic|community development|application (form|packet)|how do i|workforce|recreation|comprehensive|\.pdf",re.I)
MID=re.compile(r"planning|zoning|land.?use|development|building|codes",re.I)
DOC=re.compile(r"\.pdf|DocumentCenter/View|showpublisheddocument|getattachment|drive\.google|dropbox|/download",re.I)
PL=re.compile(r"plan|sketch|site|layout|drawing|sheet|subdivision|land dev|sald|exhibit|\bLD\b",re.I)
JUNK=re.compile(r"form|application|checklist|fee|ordinance|comprehensive|schedule|guide|manual|brochure|instruction|stormwater|minutes|agenda|budget|hazard|act 537|emergency|recreation plan|zoning map",re.I)
def go(it):
    k,base=it; out=[]
    try:
        u0=urlparse(base); s=quick(f"{u0.scheme}://{u0.netloc}"); s.delay=min(s.delay,8)
        r=s.get(base)
        if BOT_CHECK.search(r.text[:5000]): return k,[]
        host=urlparse(r.url).netloc; cand={}; mid=[]
        def scan(html,url):
            for a in BeautifulSoup(html,"html.parser").find_all("a",href=True):
                h=urljoin(url,a["href"].strip()).split("#")[0]; t=" ".join(a.get_text(" ",strip=True).split())
                if urlparse(h).netloc!=host or DOC.search(h): continue
                sl=re.sub(r"[-_/]+"," ",urlparse(h).path)
                if (A.search(t) or A.search(sl)) and not NO.search(t+" "+sl): cand.setdefault(h,t)
                elif MID.search(t+sl) and h not in mid: mid.append(h)
        scan(r.text,r.url)
        for m in mid[:4]:
            try: scan(s.get(m).text,m)
            except Exception: pass
        for h,t in list(cand.items())[:7]:
            if h in USED or h.rstrip("/") in USED: continue
            try: x=s.get(h)
            except Exception: continue
            main=BeautifulSoup(x.text,"html.parser"); docs={}
            for a in main.find_all("a",href=True):
                hh=urljoin(h,a["href"]); tt=" ".join(a.get_text(" ",strip=True).split())
                if DOC.search(hh) and not JUNK.search(tt+" "+hh.rsplit("/",1)[-1]): docs[hh]=tt
            pl=[(tt[:50],hh[-60:]) for hh,tt in docs.items() if PL.search(tt+hh)]
            if len(pl)>=2: out.append((len(pl),len(docs),t[:40],h,pl[:3]))
    except Exception as e: pass
    return k,out
with ThreadPoolExecutor(40) as ex:
    R=[x for x in ex.map(go,T.items()) if x[1]]
for k,o in sorted(R,key=lambda x:-max(z[0] for z in x[1])):
    for z in sorted(o,reverse=True)[:2]: print("DEV",k,z)
print("towns",len(R))
