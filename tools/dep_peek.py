import sys, os, base64, requests
sys.path.insert(0, "tools")
from db import connect
c = connect()
U, K = os.environ.get("SUPABASE_URL","").rstrip("/"), os.environ.get("SUPABASE_SERVICE_KEY","")
print("POL", c.execute("select policyname from pg_policies where tablename in ('objects','plan_sheets') and policyname like '%%plan%%'").fetchall())
rows = c.execute("""select s.document_id, s.page, s.path, d.title from plan_sheets s join documents d on d.id = s.document_id
   where s.document_id in ('west-whiteland-chester/agenda_12092026-1684','wyomissing-berks/agenda_12082026-1118','hanover-york/agenda_11242026-1024','college-centre/agenda_12032026-682') and s.page = (select min(page) from plan_sheets x where x.document_id = s.document_id)""").fetchall()
import pymupdf
for doc, pg, path, title in rows:
    r = requests.get(f"{U}/storage/v1/object/plans/{path}", headers={"Authorization": f"Bearer {K}", "apikey": K}, timeout=60)
    pix = pymupdf.Pixmap(r.content); small = pymupdf.Pixmap(pix, 520, int(520 * pix.height / pix.width), None) if pix.width > 520 else pix
    print("IMG", doc, pg, title[:50], "B64:" + base64.b64encode(small.tobytes("jpeg", jpg_quality=55)).decode())
