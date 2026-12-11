import os, requests, psycopg
db = psycopg.connect(os.environ["SUPABASE_DB_URL"])
U = os.environ["SUPABASE_URL"]; K = os.environ["SUPABASE_SERVICE_KEY"]; H = {"Authorization": f"Bearer {K}", "apikey": K}
d, pg = "bethlehem-city/agendad5155a6b8307", 4
paths = [r[0] for r in db.execute("select path from plan_sheets where document_id=%s and page=%s", (d, pg)).fetchall()]
db.execute("delete from plan_links where document_id=%s and page=%s", (d, pg)); db.execute("delete from plan_sheets where document_id=%s and page=%s", (d, pg)); db.commit()
for p in paths: print("DEL", p, requests.delete(f"{U}/storage/v1/object/plans", headers=H, json={"prefixes": [p]}, timeout=60).status_code)
print("TOTAL", db.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
