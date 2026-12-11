import os, base64, requests, psycopg
from io import BytesIO
db = psycopg.connect(os.environ["SUPABASE_DB_URL"])
n = db.execute("select count(*), count(distinct l.project_id) from plan_links l join plan_sheets s using (document_id, page) where greatest(s.w, s.h) < 1200").fetchone()
print("SMALL linked sheets, projects:", n)
print("TOTAL", db.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
rows = db.execute("""select l.project_id, l.document_id, l.page, l.path, p.name from plan_links l join plan_sheets s using (document_id, page)
  left join projects p on p.id::text = l.project_id where greatest(s.w, s.h) < 1200 order by random() limit 16""").fetchall()
U = os.environ["SUPABASE_URL"]; K = os.environ["SUPABASE_SERVICE_KEY"]
for pid, did, pg, path, name in rows:
    r = requests.get(f"{U}/storage/v1/object/plans/{path}", headers={"Authorization": f"Bearer {K}", "apikey": K}, timeout=60)
    from PIL import Image
    try:
        im = Image.open(BytesIO(r.content)).convert("RGB"); im.thumbnail((420, 420)); b = BytesIO(); im.save(b, "JPEG", quality=55)
        print("IMG", did, pg, (name or "")[:50], "B64:" + base64.b64encode(b.getvalue()).decode())
    except Exception as e:
        print("ERR", did, pg, r.status_code, str(e)[:80])
