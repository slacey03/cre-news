"""Probe: portals 2."""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__)); from concurrent.futures import ThreadPoolExecutor
import state_portals as S
T=json.load(open(os.path.join(os.path.dirname(__file__),"_t.json")))
def go(it):
    try: return it[0],S.from_site(it[1])
    except Exception as e: return it[0],None
n=0
with ThreadPoolExecutor(30) as ex:
    for k,t in ex.map(go,T.items()):
        n+= t is not None
        if t:
            r=dict(website="",name=k,county=""); 
            try: ok=S.count(r,t[0]); print("PORTAL",k,t,ok,r.get("docs_12mo"),r.get("dev_docs_12mo"),r.get("newest"),r.get("plan_sheets"),r.get("sample_pages"),flush=True)
            except Exception as e: print("PORTAL",k,t,"ERR",str(e)[:100],flush=True)
print("reached",n,"of",len(T))
