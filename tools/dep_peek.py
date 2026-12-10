import sys, os, base64, random, requests
sys.path.insert(0, "tools")
from db import connect
import pymupdf
c = connect()
U, K = os.environ["SUPABASE_URL"].rstrip("/"), os.environ["SUPABASE_SERVICE_KEY"]
rows = c.execute("""
 with d as (select distinct document_id from plan_sheets)
 select p.id, p.name, p.municipality, (select count(*) from plan_sheets s where s.document_id in
     (select t->>'document_id' from jsonb_array_elements(p.timeline) t)) n
   from pipeline p where exists (select 1 from jsonb_array_elements(p.timeline) t where t->>'document_id' in (select document_id from d))""").fetchall()
print("PROJECTS_WITH_PLANS", len(rows))
print("LABELS", c.execute("select coalesce(label,'(none)'), count(*) from plan_sheets group by 1 order by 2 desc limit 8").fetchall())
random.seed(5)
for pid, name, muni, n in random.sample(rows, min(8, len(rows))):
    top = c.execute("""select s.path, s.label, s.score, s.page from plan_sheets s where s.document_id in
        (select t->>'document_id' from jsonb_array_elements((select timeline from pipeline where id=%s)) t)
        order by s.score desc, s.page limit 1""", (pid,)).fetchone()
    b = requests.get(f"{U}/storage/v1/object/plans/{top[0]}", headers={"Authorization": f"Bearer {K}", "apikey": K}, timeout=60).content
    pix = pymupdf.Pixmap(b); sm = pymupdf.Pixmap(pix, 420, int(420 * pix.height / pix.width), None)
    print("IMG", pid, "|", name[:60], "|", muni, "|", n, "sheets |", top[1], top[2], "B64:" + base64.b64encode(sm.tobytes("jpeg", jpg_quality=55)).decode())
