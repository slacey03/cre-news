"""Probe: find where towns post now."""
import sys, os, re
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "collectors"))
from civicplus import PoliteSession
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urljoin, urlparse
from bs4 import BeautifulSoup
import pagewatch as W
T={"pine-allegheny":["https://www.twp.pine.pa.us/","https://www.twp.pine.pa.us/AgendaCenter"],
"north-strabane":["https://www.northstrabanetwp.com/","https://www.northstrabanetwp.com/AgendaCenter"],
"south-middleton":["https://www.smiddleton.com/","https://www.smiddleton.com/2289/Planning-Documents"],
"harmar":["https://www.harmartownship-pa.gov/"],"bridgewater":["https://www.bridgewatertwp.us/"],
"penn-westmoreland":["https://penntwp.org/"],"arnold":["https://www.cityofarnoldpa.org/agenda-and-meeting-minutes"],
"dickson-city":["https://www.dicksoncityborough.org/en-US"],"benner":["https://bennertownship.org/"],"robeson":["https://www.robesontownship.com/"],
"west-reading":["https://westreadingborough.com/"],"beaver-falls":["https://beaverfallspa.org/"],"narberth":["https://narberthpa.gov/"],
"swarthmore":["https://www.swarthmorepa.org/"],"shamokin":["http://www.shamokincity.org/"],"north-heidelberg":["https://northheidelbergtwp.org/"],
"foster":["https://fostertownship.jimdofree.com/minutes/"],"brecknock":["https://www.brecknocktownship.us/"]}
KW=re.compile(r"agenda|minute|meeting|planning|zoning|land.?develop|supervisors|council|commissioner|plans? under|packet",re.I)
BAD=re.compile(r"facebook|calendar\.aspx|mailto|tel:|\.ics|login|jobs|recreation|police|/events?/|gcal|google|outlook",re.I)
def go(item):
    k,urls=item; out=[f"=== {k}"]
    try:
        S={}; host=urlparse(urls[0]).netloc.replace("www.",""); seen=set(); queue=[(u,0) for u in urls]; n=0
        while queue and n<14:
            u,dep=queue.pop(0)
            if u in seen: continue
            seen.add(u); n+=1
            b=urlparse(u).scheme+"://"+urlparse(u).netloc
            try:
                S.setdefault(b,None); S[b]=S[b] or PoliteSession(b); S[b].delay=min(S[b].delay,10)
                r=S[b].s.get(u,timeout=40) if S[b].rp.can_fetch("ZoningTrack",u) else None
                import time; time.sleep(4)
            except Exception as e: out.append(f"  ! {u} {str(e)[:100]}"); continue
            if r is None: out.append(f"  robots {u}"); continue
            if W.BOT_CHECK.search(r.text[:5000]): out.append(f"  botcheck {u}"); break
            sp=BeautifulSoup(r.text,"html.parser"); docs=[]; nav=[]
            for a in sp.find_all("a",href=True):
                h=urljoin(u,a["href"].strip()).split("#")[0]; t=" ".join(a.get_text(" ",strip=True).split())
                if re.search(r"\.pdf|\.docx?|ViewFile|DocumentCenter/View|/download|drive\.google|showpublisheddocument",h,re.I): docs.append((t[:60],h))
                elif host in urlparse(h).netloc and KW.search(t+" "+h) and not BAD.search(h) and h not in seen: nav.append((t[:40],h))
                elif KW.search(t) and host not in urlparse(h).netloc and not BAD.search(h): out.append(f"    ext {t[:50]} -> {h[:140]}")
            new=[d for d in docs if re.search(r"2026|[._-]26\b",d[0]+d[1])]
            f=W.find_docs(r.text,u,"X",{}); m=max([d["meeting_date"] for d in f],default="-")
            out.append(f"  {r.status_code} {u} docs={len(docs)} 2026={len(new)} parsed={len(f)} newest={m} ex={[ (d[0],d[1][-70:]) for d in new[:2]]}")
            if dep<2: queue+= [(h,dep+1) for _,h in dict((h,(t,h)) for t,h in nav).values() if h not in seen][:12]
    except Exception as e: out.append("  ERR "+str(e)[:200])
    return "\n".join(dict.fromkeys(out))
with ThreadPoolExecutor(9) as ex:
    for o in ex.map(go,T.items()): print(o,flush=True)
