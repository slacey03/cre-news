"""Probe: list what the new plan pages would collect, and sample plan sheets."""
import sys, os, requests, time, datetime
H=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,H); sys.path.insert(0,os.path.join(H,"..","collectors")); sys.argv=[sys.argv[0]]
import pagewatch as W, plan_sheets as P
cut=(datetime.date.today()-datetime.timedelta(days=730)).isoformat()
keys=[s for s in W.SITES if s[0].endswith("-plans") or s[0] in("jenkintown-montgomery","swatara-dauphin","archbald-lackawanna","west-brandywine-chester")]
for key,name,co,pages in keys:
    for u,b,o in [(list(p)+[None])[:3] for p in pages]:
        if not (o or {}).get("undated"): continue
        try:
            s=W.PoliteSession(u.split("/",3)[0]+"//"+u.split("/")[2]); r=s.get(u); D=W.find_docs(r.text,u,b,o,fallback_date=datetime.date.today()); K=[d for d in D if d["meeting_date"]>=cut]
            print("##",key,"botcheck" if W.BOT_CHECK.search(r.text[:5000]) else "",len(D),"->",len(K))
            for i,d in enumerate(sorted(K,key=lambda d:d["meeting_date"],reverse=True)):
                n=""
                if i<9:
                    try: x=s.get(d["url"]).content; a=P.sheets_of(x); n=f"{a[0]}p {a[1]} sheets {len(x)//1000}KB"
                    except Exception as e: n="ERR "+str(e)[:70]
                print("  ",d["meeting_date"],d["kind"],d["title"][:110],"|",n,flush=True)
        except Exception as e: print("ERR",key,str(e)[:200])
