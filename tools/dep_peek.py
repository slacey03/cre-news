import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("H", c.execute("select email_hash, note, expires_at from members where email_hash like '0faa0a8c0c%%'").fetchall())
