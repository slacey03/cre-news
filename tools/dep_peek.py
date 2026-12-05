import os, psycopg
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
for pat in ["%imperial way%", "%ruppsville%", "%sunset orchard%"]:
    for r in c.execute("select municipality, name, address, status, last_seen, lat is not null from pipeline where lower(coalesce(address,'')||' '||name) like %s limit 5", (pat,)):
        print(pat, r)
