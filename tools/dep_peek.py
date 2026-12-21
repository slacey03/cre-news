"""Probe: which towns' agenda pages open a meeting portal."""
import sys, os, re, json, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import PoliteSession, UA
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
from concurrent.futures import ThreadPoolExecutor
T=json.load(open(os.path.join(os.path.dirname(__file__),"_t.json")))
P=re.compile(r"[\w-]+\.(?:portal|api)\.civicclerk\.com|[\w-]+\.civicweb\.net|[\w-]+\.legistar\.com|[\w-]+\.iqm2\.com|[\w-]+\.granicus\.com|[\w-]+\.novusagenda\.com|[\w-]+\.primegov\.com|[\w-]+\.escribemeetings\.com|[\w-]+\.municodemeetings\.com|go\.boarddocs\.com/[\w/]+|meetings\.municode\.com/[\w/?=&]+|[\w-]+\.diligent\.community|ecode360\.com/(?:documents/pub/)?[A-Z]{2}\d{4}/?(?:documents)?",re.I)
def go(it):
    k,base=it; found={}
    try:
        host=urlparse(base); b=f"{host.scheme}://{host.netloc}"; s=PoliteSession(b)
        s._retry=lambda u,tries=1: s.s.get(u,timeout=40)
        pages=[base]; done=set()
        while pages and len(done)<5:
            u=pages.pop(0)
            if u in done: continue
            done.add(u); r=s.get(u); t=r.text
            for m in P.findall(r.url+" "+t): found.setdefault(m.lower(),u)
            i=t.find("civicclerkcdn")
            if i>0: found["EMBED "+re.sub(r"\s+"," ",t[max(0,i-60):i+60])]=u; [found.setdefault("ATTR "+a,u) for a in re.findall(r"(?:tenant|data-)[\w-]*=[\"'][\w.:/-]*[\"']",t[max(0,i-700):i+500])[:8]]
            if len(done)==1:
                for a in BeautifulSoup(t,"html.parser").find_all("a",href=True):
                    h=urljoin(r.url,a["href"]).split("#")[0]; tx=a.get_text(" ",strip=True)
                    if re.search(r"agenda|minutes|public meetings",tx+h,re.I) and urlparse(h).netloc.replace("www.","")==urlparse(r.url).netloc.replace("www.","") and "AgendaCenter" not in h and not h.lower().endswith(".pdf"): pages.append(h)
        return k,found
    except Exception as e: return k,{"ERR":str(e)[:80]}
with ThreadPoolExecutor(24) as ex:
    for k,f in ex.map(go,T.items()):
        if f and "ERR" not in f: print(k,json.dumps(f)[:700],flush=True)
