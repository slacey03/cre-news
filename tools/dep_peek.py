import sys, os, subprocess, base64, random, requests
sys.path.insert(0, "tools")
env = dict(os.environ, PLAN_RESET="yes", PLAN_DEBUG="1", PLAN_MINUTES="25")
r = subprocess.run([sys.executable, "tools/plan_sheets.py", "80"], env=env, capture_output=True, text=True)
for l in r.stdout.splitlines():
    if any(k in l for k in ("reset", "plans:", "checked", "KEEP", "skip")): print("LOG", l[:200])
print("ERR", r.stderr[-400:])
from db import connect
import pymupdf
c = connect()
U, K = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
rows = c.execute("select document_id, page, path from plan_sheets").fetchall()
random.seed(3); pick = random.sample(rows, min(10, len(rows)))
for doc, pg, path in pick:
    b = requests.get(f"{U}/storage/v1/object/plans/{path}", headers={"Authorization": f"Bearer {K}", "apikey": K}, timeout=60).content
    pix = pymupdf.Pixmap(b); sm = pymupdf.Pixmap(pix, 420, int(420 * pix.height / pix.width), None)
    print("IMG", doc, pg, "B64:" + base64.b64encode(sm.tobytes("jpeg", jpg_quality=55)).decode())
