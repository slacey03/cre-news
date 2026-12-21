"""Probe: why sheets with text are unmatched."""
import os, sys, re, collections
sys.path.insert(0, os.path.dirname(__file__)); sys.argv=[sys.argv[0]]
from db import connect
import plan_sheets as P
c = connect()
sheets = c.execute("select document_id, page, score, label, text from plan_sheets").fetchall()
linked = {(d,p) for d,p in c.execute("select document_id, page from plan_links").fetchall()}
docs = sorted({s[0] for s in sheets}); projs = {}
for i in range(0,len(docs),200):
    for pid,name,address,applicant,owner,parcel,doc,town in c.execute("""select p.id::text,p.name,p.address,p.applicant,p.owner,p.parcel,t->>'document_id',p.municipality
        from pipeline p, jsonb_array_elements(p.timeline) t where t->>'document_id' = any(%s)""",(docs[i:i+200],)).fetchall():
        projs.setdefault(doc,{})[pid]=dict(name=name,address=address,applicant=applicant,owner=owner,parcel=parcel,town=town)
havep = {r[0] for r in c.execute("select distinct project_id from plan_links").fetchall()}
bydoc = collections.defaultdict(list)
for d,p,sc,l,t in sheets:
    if (d,p) not in linked: bydoc[d].append((p,sc,l,t))
nolink = [d for d in bydoc if not any(x==d for x,_ in linked)]
cat = collections.Counter(); cd = collections.defaultdict(set)
ex = collections.defaultdict(list)
for d,ss in bydoc.items():
    cs = projs.get(d,{})
    for p,sc,l,t in ss:
        if not cs: k='nocand'
        else:
            r = sorted(((P.match_score(t,x),pid) for pid,x in cs.items()), key=lambda z:-z[0][0])
            b=r[0][0][0]; s2=r[1][0][0] if len(r)>1 else -1
            k = 'tie' if b>=4 and b==s2 else ('weak2-4' if b>=1.5 else 'zero')
            if len(cs)==1: k+='-onlyone'
            tied=[cs[pid] for (z,_),pid in r if z==b][:4]
            if (d not in nolink): k+='-docHasLink'
            ex[k].append((d,p,b,r[0][0][1],[(x['name'],x['address']) for x in tied],' '.join((t or '').split())[:260]))
        cat[k]+=1; cd[k].add(d)
for k in cat: print("CAT",k,cat[k],len(cd[k]))
import random; random.seed(3)
def m(s): return re.sub(r'\S+@\S+|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}','[x]',str(s))
for k in ex:
    if k.endswith('docHasLink'): continue
    seen=set(); L=ex[k][:]; random.shuffle(L); n=0
    for e in L:
        if e[0] in seen: continue
        seen.add(e[0]); n+=1
        if n>14: break
        print("EX",k,m(e))
