"""Probe: candidates after cap change; spot-check today's links."""
import os, sys, re, random
sys.path.insert(0, os.path.dirname(__file__)); sys.argv=[sys.argv[0]]
from db import connect
import plan_sheets as P
c=connect(); C=c.execute(P.CANDIDATES,(P.DETECTOR,1000)).fetchall(); print("CAND",len(C),[x[0] for x in C][:8])
print("NOW",c.execute("select count(*),count(distinct project_id) from plan_links").fetchone())
m=lambda s: re.sub(r'\S+@\S+|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}','[x]',str(s))
R=c.execute("""select l.document_id,l.page,l.how,p.name,p.address,left(regexp_replace(s.text,'\\s+',' ','g'),170) from plan_links l join pipeline p on p.id=l.project_id join plan_sheets s using(document_id,page)
 where s.created_at > now()-interval '3 hours'""").fetchall()
random.seed(1); seen=set(); n=0; random.shuffle(R)
for r in R:
    if (r[0],r[3]) in seen: continue
    seen.add((r[0],r[3])); n+=1
    if n<=45: print("L",m(r))
print("PLANPOST docs", c.execute("select municipality_key,count(*) from documents where meta->>'plan_post'='true' group by 1").fetchall())
print("HEALTH left", c.execute("select count(*) from documents where extracted_at is null").fetchone())
