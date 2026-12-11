import subprocess, os, sys
sys.path.insert(0, "tools")
from db import connect
connect().execute("delete from phl_zoning").connection.commit() if False else None
c0 = connect(); c0.execute("truncate phl_zoning"); c0.commit()
subprocess.run([sys.executable, "-u", "tools/phl_zoning.py"], check=True)
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("PHL", c.execute("select source, count(*), min(event_date), max(event_date) from phl_zoning group by 1").fetchall())
print("PHL joined", c.execute("select count(*) from phl_zoning z where source='zba' and exists (select 1 from phl_zoning p where p.source='permit' and p.number = z.related_permit)").fetchone())
env = dict(os.environ, LINK_DRY="1")
r = subprocess.run([sys.executable, "-u", "tools/link_projects.py"], env=env, capture_output=True, text=True)
import re
print("LINK", "\n".join(l for l in r.stdout.splitlines() if re.search(r"DRY RUN|DRY status|mentions", l)), r.stderr[-800:])
print("PHLCATS", c.execute("select source, count(*) filter (where description ~* 'single[- ]family|two[- ]family|household living|accessory|roof ?deck|deck|fence|garage|sign') from phl_zoning group by 1").fetchall())
