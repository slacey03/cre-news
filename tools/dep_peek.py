"""Probe: dry run of new plan matching (rolled back)."""
import os, sys, re, random
sys.path.insert(0, os.path.dirname(__file__)); sys.argv=[sys.argv[0]]
from db import connect
import plan_sheets as P
c = connect()
before={(a,b,d) for a,b,d in c.execute("select project_id,document_id,page from plan_links").fetchall()}
c.commit()
class W:   # same connection, but nothing is committed
    def __init__(s,c): s.c=c
    def execute(s,*a): return s.c.execute(*a)
    def cursor(s): return s.c.cursor()
    def commit(s): pass
    def transaction(s):
        import contextlib; return contextlib.nullcontext()
P.assign(W(c))
rows=c.execute("""select l.project_id,l.document_id,l.page,l.how,left(regexp_replace(s.text,'\\s+',' ','g'),150),(select name from pipeline p where p.id=l.project_id), s.w,s.h
 from plan_links l join plan_sheets s using(document_id,page)""").fetchall()
c.rollback()
after={r[:3] for r in rows}
m=lambda s: re.sub(r'\S+@\S+|\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}','[x]',str(s))
print("GAIN",len(after-before),"LOST",len(before-after), "projects", len({x[0] for x in before}),"->",len({x[0] for x in after}))
for x in sorted(before-after): print("LOST",x, c.execute("select name from pipeline where id=%s",(x[0],)).fetchone())
random.seed(5)
for k in ("inside","only project in this document; street"):
    L=[r for r in rows if r[3].startswith(k)]; print(k,len(L),len({r[1] for r in L}))
    for r in random.sample(L,min(1,len(L))): print("G",m(r[1:]))
print("INDB", c.execute("select count(*) from plan_links").fetchone())
sec=lambda t,f: print("##",t,f())
q=lambda s,*a: c.execute(s,a).fetchall()
sec("venango docs without twin", lambda: q("select count(*) from documents a where municipality_key='plum-venango' and not exists (select 1 from documents b where b.municipality_key='plum-allegheny' and b.url=a.url)"))
sec("venango pipeline sources", lambda: q("select split_part(t->>'document_id','/',1), count(*) from pipeline p, jsonb_array_elements(p.timeline) t where p.municipality_key='plum-venango' group by 1"))
print(q("select table_name, column_name from information_schema.columns where table_schema='public' and column_name in ('document_id','pipeline_id','project_id') order by 1"))
