import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
for r in c.execute("""select id, name, address, municipality, status, lat, lon, first_seen, last_seen, mentions, jsonb_array_length(timeline::jsonb)
                      from pipeline where (name ilike '%%lumber%%' or address ilike '%%lumber%%' or request ilike '%%lumber st%%')""").fetchall():
    print("P", r)
for r in c.execute("""select id, name, address, municipality, status, lat, lon from pipeline where municipality_key ilike 'macungie%%' order by last_seen desc nulls last limit 15""").fetchall():
    print("M", r)
for r in c.execute("""select id, data->>'title', data->>'published' from news_articles where data->>'title' ilike '%%lumber%%' or (data->>'title' ilike '%%macungie%%' and data->>'title' ilike '%%apartment%%')""").fetchall():
    print("A", r)
