"""Probe: remove false-positive plan sheets (presentation slides / library slides)."""
import os, psycopg, requests
c = psycopg.connect(os.environ["SUPABASE_DB_URL"])
SB, KEY = os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"]
cond = """(document_id in ('schuylkill-chester-plans/agendaa42b46482d79','schuylkill-chester-plans/agendaddd4b77452b7'))
       or (document_id = 'upper-uwchlan-chester/agenda486cfe0655b0' and page between 72 and 84 and coalesce(label,'') = '')"""
paths = [r[0] for r in c.execute(f"select path from plan_sheets where {cond}").fetchall()]
print("SHEETS", len(paths))
h = {"Authorization": f"Bearer {KEY}", "apikey": KEY}
r = requests.delete(f"{SB}/storage/v1/object/plans", headers=h, json={"prefixes": paths}, timeout=60)
print("STORAGE", r.status_code, len(r.json()) if r.ok else r.text[:200])
print("LINKS_DEL", c.execute(f"delete from plan_links where {cond}").rowcount)
print("SHEETS_DEL", c.execute(f"delete from plan_sheets where {cond}").rowcount)
c.commit()
print("LINKS", c.execute("select count(*), count(distinct project_id) from plan_links").fetchone())
