import sys, re
sys.path.insert(0, "tools")
from db import connect
c = connect()
src = c.execute("select pg_get_functiondef('public.news_pins'::regproc)").fetchone()[0]
body = re.search(r"\$function\$(.*)\$function\$", src, re.S).group(1).replace("public.has_news() and", "")
q = body.strip().rstrip(';').replace('%', '%%')
for aid in ['ec3e1f4a08b4', '69c850d32493', '91226e8e6dc2', 'cf85dfe5f305']:
    print("PIN", aid, c.execute(f"select * from ({q}) x(article_id, lat, lon, project_id, project_name, project_status, last_seen) where article_id = %s", (aid,)).fetchall())
for r in c.execute("select id, name, address, lat, lon, jsonb_array_length(timeline::jsonb) from pipeline where municipality_key='upper-macungie' and (name ilike '%%sheetz%%' or address ilike '%%imperial%%')").fetchall(): print("PROJ", r)
