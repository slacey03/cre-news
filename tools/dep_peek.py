"""Probe: remove the wrong-county copy of Plum Borough's documents, and status-table 'sheets'."""
import os, sys, requests
sys.path.insert(0, os.path.dirname(__file__)); sys.argv=[sys.argv[0]]
from db import connect
import plan_sheets as P
c = connect(); q=lambda s,*a: c.execute(s,a).fetchall()
ids=[r[0] for r in q("select id from documents where municipality_key='plum-venango'")]
twins=q("select count(*) from documents a where municipality_key='plum-venango' and exists (select 1 from documents b where b.municipality_key='plum-allegheny' and b.url=a.url)")[0][0]
pids=[r[0] for r in q("select id from pipeline where municipality_key='plum-venango'")]
used=q("select (select count(*) from watch_stars where pipeline_id = any(%s)), (select count(*) from alert_sent where pipeline_id = any(%s))",pids,pids)[0]
print("docs",len(ids),"twins",twins,"projects",len(pids),"starred/alerted",used)
def drop(rows):
    paths=[r[2] for r in rows]
    for i in range(0,len(paths),100):
        r=requests.delete(f"{P.SB_URL}/storage/v1/object/{P.BUCKET}",headers={"Authorization":f"Bearer {P.SB_KEY}","apikey":P.SB_KEY},json={"prefixes":paths[i:i+100]},timeout=60); print("storage",r.status_code)
    for d,p,_ in rows:
        c.execute("delete from plan_links where document_id=%s and page=%s",(d,p)); c.execute("delete from plan_sheets where document_id=%s and page=%s",(d,p))
tab=[(d,p,pa) for d,p,pa,t in q("select document_id,page,path,text from plan_sheets") if P.STATUS_TABLE.search(t or "")]
print("status tables",len(tab),sorted({x[0] for x in tab})[:30])
if len(tab)<=40: drop(tab)
if len(ids)==twins==53 and used[0]==0:
    drop(q("select document_id,page,path from plan_sheets where document_id = any(%s)",ids))
    c.execute("delete from plan_docs where document_id = any(%s)",(ids,))
    c.execute("delete from project_parties where pipeline_id = any(%s)",(pids,))
    c.execute("delete from pipeline where municipality_key='plum-venango' and not exists (select 1 from jsonb_array_elements(timeline) t where t->>'document_id' not like 'plum-venango/%%')", ())
    print("deleted docs", c.execute("delete from documents where municipality_key='plum-venango'").rowcount)
c.commit()
P.assign(c)
print("AFTER", q("select count(*),count(distinct project_id) from plan_links"), q("select municipality,county,count(*) from pipeline where municipality ilike 'plum %%' group by 1,2"))
