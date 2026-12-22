"""Probe (read-only): spot-check projects linked to plan sheets."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
for pid in ("0a1fb107d8d147e4","d6982db32bb5706c","cd976d348ef817dc","ceaa4d51aac4acbd"):
    print("P", c.execute("select id, name, address, municipality from pipeline where id::text=%s", (pid,)).fetchone())
print("T bysrc", c.execute("""select split_part(document_id,'/',1) k, count(distinct project_id) from plan_links group by 1 order by 2 desc limit 40""").fetchall())
