import os, base64, requests, psycopg
from io import BytesIO
from PIL import Image
db = psycopg.connect(os.environ["SUPABASE_DB_URL"])
U = os.environ["SUPABASE_URL"]; K = os.environ["SUPABASE_SERVICE_KEY"]; H = {"Authorization": f"Bearer {K}", "apikey": K}
bad = db.execute(r"""select document_id, page, path from plan_sheets where greatest(w, h) < 1200
  and text ~* '\mdear\s+(mr|ms|mrs|dr|sir|madam|members|board)\M|\msincerely\M|\mregards\M|respectfully submitted'""").fetchall()
print("LETTERS", len(bad))
for d, pg, path in bad:
    db.execute("delete from plan_links where document_id=%s and page=%s", (d, pg)); db.execute("delete from plan_sheets where document_id=%s and page=%s", (d, pg))
    requests.delete(f"{U}/storage/v1/object/plans", headers=H, json={"prefixes": [path]}, timeout=60)
db.commit()
print("SMALL", db.execute("select count(*), count(distinct l.project_id) from plan_links l join plan_sheets s using (document_id, page) where greatest(s.w, s.h) < 1200").fetchone())
print("TOTAL", db.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
print("COUNTY", db.execute("""select p.county, count(distinct l.project_id) from plan_links l join projects p on p.id::text = l.project_id group by 1 order by 2 desc limit 12""").fetchall())
rows = db.execute("""select l.document_id, l.page, l.path, p.name, p.municipality from plan_links l join plan_sheets s using (document_id, page)
  join projects p on p.id::text = l.project_id where s.created_at > now() - interval '6 hours' order by random() limit 16""").fetchall()
for did, pg, path, name, muni in rows:
    r = requests.get(f"{U}/storage/v1/object/plans/{path}", headers=H, timeout=60)
    try:
        im = Image.open(BytesIO(r.content)).convert("RGB"); im.thumbnail((420, 420)); b = BytesIO(); im.save(b, "JPEG", quality=55)
        print("IMG", did, pg, f"{muni}: {name}"[:70], "B64:" + base64.b64encode(b.getvalue()).decode())
    except Exception as e:
        print("ERR", did, pg, r.status_code, str(e)[:80])
