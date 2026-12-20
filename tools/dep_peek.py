"""Probe (read-only): project counts by county, past 12 months."""
import os, sys, json
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
rows = c.execute("""select trim(x), count(*) from pipeline, unnest(string_to_array(county,'/')) x
                    where last_seen >= current_date - 365 group by 1 order by 2 desc""").fetchall()
print("T CTY " + json.dumps(rows))
