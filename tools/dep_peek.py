"""Probe: test single-project street rule + look for table/letter pages among linked sheets."""
import os, sys, re, collections, random
sys.path.insert(0, os.path.dirname(__file__)); sys.argv=[sys.argv[0]]
from db import connect
import plan_sheets as P, addr
c = connect()
m = lambda s: re.sub(r'\S+@\S+|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}','[x]',str(s))
sheets = c.execute("select document_id, page, score, label, text, w, h from plan_sheets").fetchall()
links = {(d,p):(pid,h) for d,p,pid,h in c.execute("select document_id,page,project_id,how from plan_links").fetchall()}
docs = sorted({s[0] for s in sheets}); projs = {}
for i in range(0,len(docs),200):
    for pid,name,address,ap,ow,par,doc in c.execute("""select p.id::text,p.name,p.address,p.applicant,p.owner,p.parcel,t->>'document_id'
        from pipeline p, jsonb_array_elements(p.timeline) t where t->>'document_id' = any(%s)""",(docs[i:i+200],)).fetchall():
        projs.setdefault(doc,{})[pid]=dict(name=name,address=address,applicant=ap,owner=ow,parcel=par)
havep={v[0] for v in links.values()}
SUF=r"(?:road|rd|street|st|avenue|ave|drive|dr|lane|ln|pike|boulevard|blvd|court|ct|circle|way|place|pl|highway|hwy|parkway|pkwy)"
def streets(a):
    return {(" ".join(x.group(1).lower().split()), x.group(2).lower()) for x in re.finditer(r"((?:[A-Z][A-Za-z'.]+\s+){1,3})("+SUF+r")\b", a or "", re.I)}
new=[]
for d,p,sc,l,t,w,h in sheets:
    if (d,p) in links: continue
    cs=projs.get(d,{})
    if len(cs)!=1: continue
    pid,pr=next(iter(cs.items())); tl=" ".join((t or "").lower().split())
    kw=sum(1 for rx in P.PLAN_WORDS if rx.search(t or ""))
    hit=[n for n,s in streets(pr['address']) if re.search(rf"\b{re.escape(n)}\s+{SUF}\b", tl)]
    if hit: new.append((d,p,pid,pr['name'],pr['address'],hit,kw,l,tl[:200],w,h))
print("NEW", len(new), "sheets", len({x[2] for x in new}), "projects", len({x[2] for x in new}-havep), "projects without any plan now")
seen=collections.Counter()
for x in new:
    seen[x[2]]+=1
    if seen[x[2]]<=2: print("N", x[2] in havep, m((x[0],x[1],x[3],x[4],x[5],x[6],x[7],x[8])))
TB=re.compile(r"app(lication)?\.? ?(no|#)|expir|extension|date received|review period|plans in process|status report|escrow|action date",re.I)
sus=[]
for d,p,sc,l,t,w,h in sheets:
    if (d,p) not in links: continue
    dates=len(re.findall(r"\b\d{1,2}[/-]\d{1,2}[/-]\d{2,4}\b",t or "")); tb=len(TB.findall(t or "")); dol=(t or "").count("$")
    draw=bool(re.search(r"\bscale\b|\bnorth\b|\blegend\b|1\"\s*=",t or "",re.I))
    if (dates>=8 and tb>=2) or dol>=8 or (tb>=4 and not draw): sus.append((dates,tb,dol,draw,d,p,links[(d,p)],m(" ".join((t or "").split())[:230])))
print("SUS",len(sus))
for s in sorted(sus,key=lambda s:(s[3],-s[1]))[:90]: print("S",s)
# whole reports: linked sheets with many words and few drawing words
r=[]
for d,p,sc,l,t,w,h in sheets:
    if (d,p) in links and max(w,h)<1200 and not re.search(r"\bscale\b|\bnorth\b|1\"\s*=",t or "",re.I) and len((t or "").split())>250: r.append((d,p,links[(d,p)][1],m(" ".join(t.split())[:200])))
print("LETTERSIZE",len(r))
for x in r[:40]: print("L",x)
random.seed(21); pool=[s for s in sheets if (s[0],s[1]) in links]
for d,p,sc,l,t,w,h in random.sample(pool,25): print("R",d,p,links[(d,p)][1],round(w),round(h),m(" ".join((t or '').split())[:150]))
