import os, requests, psycopg
db = psycopg.connect(os.environ["SUPABASE_DB_URL"])
d, pg = "gettysburg-adams/agenda_09162026-207", 45
paths = [r[0] for r in db.execute("select path from plan_sheets where document_id=%s and page=%s", (d, pg)).fetchall()]
db.execute("delete from plan_links where document_id=%s and page=%s", (d, pg)); db.execute("delete from plan_sheets where document_id=%s and page=%s", (d, pg))
db.execute("update plan_docs set sheets = greatest(coalesce(sheets,1) - 1, 0) where document_id=%s", (d,)); db.commit()
U = os.environ["SUPABASE_URL"]; K = os.environ["SUPABASE_SERVICE_KEY"]
for p in paths:
    r = requests.delete(f"{U}/storage/v1/object/plans", headers={"Authorization": f"Bearer {K}", "apikey": K}, json={"prefixes": [p]}, timeout=60); print("DEL", p, r.status_code)
