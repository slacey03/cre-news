import subprocess, os, sys, re
sys.path.insert(0, "tools")
subprocess.run([sys.executable, "-u", "tools/pgh_permits.py"], check=True)
from db import connect
c = connect()
print("PGH", c.execute("select permit_type, count(*), count(*) filter (where work_type ilike 'new%%') from pgh_permits group by 1").fetchall())
env = dict(os.environ, LINK_DRY="1")
r = subprocess.run([sys.executable, "-u", "tools/link_projects.py"], env=env, capture_output=True, text=True)
print("LINK", "\\n".join(l for l in r.stdout.splitlines() if re.search(r"DRY RUN|mentions", l)), r.stderr[-800:])
