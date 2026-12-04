"""Read-only: the dashboard's slim select works; counties filled."""
import os, psycopg
SLIM = "id,municipality_key,municipality,county,name,address,parcel,plan_numbers,owner,applicant,zoning,use,size,acres,square_feet,category,stage,outcome,request,boards,first_seen,last_seen,mentions,news,news_first,status,lat,lon"
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    n, size = c.execute(f"select count(*), pg_size_pretty(sum(pg_column_size(row({SLIM})))) from pipeline").fetchone()
    print("SLIM", n, "projects, list size", size)
    print("NOCOUNTY", c.execute("select count(*) from pipeline where county is null").fetchone()[0])
    for r in c.execute("select county, count(*) from pipeline group by 1 order by 2 desc limit 25"): print("  ", r)
