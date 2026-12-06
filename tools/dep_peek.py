import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("IMP", c.execute("select id, name, address, lat, lon from pipeline where address ilike '7660 imperial%'").fetchall())
