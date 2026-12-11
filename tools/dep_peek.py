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
print("RECENT", db.execute("select count(*), max(checked_at), now() from plan_docs where checked_at > now() - interval '1 day'").fetchone())
print("TOTAL", db.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
rows = db.execute("""select l.document_id, l.page, l.path, p.name, p.name from plan_links l join plan_sheets s using (document_id, page)
  join projects p on p.id::text = l.project_id join plan_docs x on x.document_id = l.document_id where x.checked_at > now() - interval '1 day' order by random() limit 16""").fetchall()
for did, pg, path, name, muni in rows:
    r = requests.get(f"{U}/storage/v1/object/plans/{path}", headers=H, timeout=60)
    try:
        im = Image.open(BytesIO(r.content)).convert("RGB"); im.thumbnail((420, 420)); b = BytesIO(); im.save(b, "JPEG", quality=55)
        print("IMG", did, pg, f"{muni}: {name}"[:70], "B64:" + base64.b64encode(b.getvalue()).decode())
    except Exception as e:
        print("ERR", did, pg, r.status_code, str(e)[:80])
