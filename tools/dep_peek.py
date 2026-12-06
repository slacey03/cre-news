import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
for r in c.execute("""select id, name, address, status, lat, lon, first_seen, last_seen, mentions from pipeline
                      where municipality_key='macungie' and (name ilike '%%lumber%%' or name ilike '%%young%%')""").fetchall(): print("P", r)
