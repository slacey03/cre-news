import subprocess, sys
sys.path.insert(0, "tools")
for cmd in (["python", "tools/link_projects.py"], ["python", "tools/geocode.py"]):
    r = subprocess.run(cmd, capture_output=True, text=True)
    print("RUN", cmd[1], r.returncode, (r.stdout[-600:] + r.stderr[-600:]).replace("\n", " | "))
from db import connect
c = connect()
print("S", c.execute("""select m.county, p.name from pipeline p join municipalities m on m.key=p.municipality_key
  where p.name in ('Development near Stallings Road','Project Washington') or p.name like 'Dave''s Hot Chicken%%'""").fetchall())
