import sys, re
sys.path.insert(0, "tools")
from db import connect
c = connect()
src = c.execute("select pg_get_functiondef('public.news_pins'::regproc)").fetchone()[0]
print("DEF", src.replace("\n", " ")[:1500])
body = re.search(r"\$function\$(.*)\$function\$", src, re.S).group(1).replace("public.has_news() and", "")
for r in c.execute(f"select * from ({body.strip().rstrip(';')}) x where lat between 40.575 and 40.595 and lon between -75.64 and -75.61").fetchall():
    print("PIN", r)
for r in c.execute("select id, name, address, lat, lon from pipeline where lat between 40.578 and 40.590 and lon between -75.635 and -75.615").fetchall():
    print("NEAR", r)
for r in c.execute("select id, title from news_articles where title ilike '%%upper macungie%%' and title ilike '%%fuel%%'").fetchall():
    print("ART", r)
