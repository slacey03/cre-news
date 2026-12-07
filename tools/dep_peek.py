import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
for r in c.execute("""select m.key, m.name, m.county, p.id, p.name, p.address from pipeline p join municipalities m on m.key=p.municipality_key
                      where m.county in ('Cabarrus','New Castle','Nazareth','Wyoming','Jefferson')""").fetchall(): print("S", r)
