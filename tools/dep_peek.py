import sys, re
sys.path.insert(0, "tools")
from db import connect
c = connect()
src = c.execute("select pg_get_functiondef('public.news_pins'::regproc)").fetchone()[0]
q = re.search(r"\$function\$(.*)\$function\$", src, re.S).group(1).replace("public.has_news() and", "").strip().rstrip(';').replace('%', '%%')
rows = c.execute(f"select * from ({q}) z").fetchall()
print("TOTAL", len(rows))
for r in rows:
    if r[0] in ('ec3e1f4a08b4', '69c850d32493', '91226e8e6dc2', 'cf85dfe5f305'): print("PIN", r)
