import sys, time, json
sys.path.insert(0, "tools")
from db import connect
c = connect()
SLIM = 'id,municipality_key,municipality,county,name,address,parcel,plan_numbers,owner,applicant,zoning,use,size,acres,square_feet,category,stage,outcome,request,boards,first_seen,last_seen,mentions,news,news_first,status,lat,lon'
cols = SLIM.split(",")
print("BYTES", c.execute("select " + ", ".join(f"sum(coalesce(pg_column_size({x}),0))::bigint" for x in cols) + " from pipeline").fetchone())
print("COLS", cols)
for off in (0, 10000, 28000):
    t = time.time(); c.execute(f"select {SLIM} from pipeline order by last_seen desc nulls last, id limit 1000 offset {off}").fetchall(); print("PAGE", off, round(time.time()-t, 2))
print("POLICY", c.execute("select polname, pg_get_expr(polqual, polrelid) from pg_policy where polrelid='pipeline'::regclass").fetchall())
print("HASZ", c.execute("select pg_get_functiondef('public.has_zoning'::regproc)").fetchone()[0][:600])
c.execute("begin"); c.execute("set local role authenticated"); c.execute("""select set_config('request.jwt.claims', '{"sub":"00000000-0000-0000-0000-000000000000","email":"x@example.com","role":"authenticated"}', true)""")
t = time.time(); n = len(c.execute(f"select {SLIM} from pipeline order by last_seen desc nulls last, id limit 1000").fetchall()); print("AUTHPAGE", n, round(time.time()-t, 2))
c.execute("rollback")
