"""Probe: refresh West Brandywine plan postings; county check on portal towns."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__)); sys.argv=[sys.argv[0]]
from db import connect
c=connect(); k='west-brandywine-chester'; d=json.load(open(f'data/{k}/documents.json')); n=0
for i,v in d.items():
    t=open(f'data/{k}/text/{i}.txt').read().replace("\x00","")
    n+=c.execute("update documents set body=%s, chars=%s, meta=coalesce(meta,'{}'::jsonb)||'{\"plan_post\":true}'::jsonb, extracted_at=null where id=%s and coalesce(meta->>'plan_post','')<>'true'",(t,len(t),f'{k}/{i}')).rowcount
for b,l in (('Planning Commission','Planning%'),('Zoning Hearing','Zoning Hearing%')):
    print("boards",c.execute("update documents set board=%s where municipality_key in ('ferguson-centre','pine-allegheny') and board ~ '20[0-9][0-9]' and board ilike %s",(b,'%'+l)).rowcount)
c.commit(); print("updated",n)
print(c.execute("select municipality_key,count(*),count(*) filter (where extracted_at is null) from documents where meta->>'plan_post'='true' group by 1").fetchall())
