import subprocess, os, sys
subprocess.run([sys.executable, "-u", "tools/phl_zoning.py"], check=True)
sys.path.insert(0, "tools")
from db import connect
c = connect()
print("PHL", c.execute("select source, count(*), min(event_date), max(event_date) from phl_zoning group by 1").fetchall())
print("PHL joined", c.execute("select count(*) from phl_zoning z where source='zba' and exists (select 1 from phl_zoning p where p.source='permit' and p.number = z.related_permit)").fetchone())
env = dict(os.environ, LINK_DRY="1")
r = subprocess.run([sys.executable, "-u", "tools/link_projects.py"], env=env, capture_output=True, text=True)
print("LINK", r.stdout[-2500:], r.stderr[-1500:])
