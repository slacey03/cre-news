import sys, os, base64, random, requests
sys.path.insert(0, "tools")
from db import connect
import pymupdf
c = connect()
U, K = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
print("HOW", c.execute("select split_part(how,';',1), count(*) from plan_links group by 1 order by 2 desc").fetchall())
projs = c.execute("""select l.project_id, p.name, p.address, p.municipality, count(*) from plan_links l join pipeline p on p.id::text = l.project_id
   group by 1,2,3,4 order by random()""").fetchall()
random.seed(9)
for pid, name, address, muni, n in projs[:10]:
    path, label, how = c.execute("select path, label, how from plan_links where project_id=%s order by score desc, page limit 1", (pid,)).fetchone()
    b = requests.get(f"{U}/storage/v1/object/plans/{path}", headers={"Authorization": f"Bearer {K}", "apikey": K}, timeout=60).content
    pix = pymupdf.Pixmap(b); sm = pymupdf.Pixmap(pix, 420, int(420 * pix.height / pix.width), None)
    print("IMG", (name or "")[:55], "|", address, "|", muni, "|", n, "sheets |", label, "|", how, "B64:" + base64.b64encode(sm.tobytes("jpeg", jpg_quality=55)).decode())
