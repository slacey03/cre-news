"""Read-only: projects we already have for the blocked towns (via LVPC and news)."""
import os, psycopg
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    for m in ["Upper Macungie", "Lower Macungie", "Palmer", "South Whitehall"]:
        n, com = c.execute("select count(*), count(*) filter (where category in ('retail','restaurant','commercial','industrial','office','mixed use','medical','hospitality')) from pipeline where municipality ilike %s", (m + "%",)).fetchone()
        print("MUNI", m, n, "projects;", com, "commercial/industrial")
        for r in c.execute("select name, category, last_seen from pipeline where municipality ilike %s and category in ('retail','restaurant','commercial','industrial','office','mixed use','medical','hospitality') order by last_seen desc limit 5", (m + "%",)):
            print("    ", (r[0] or "")[:60], "|", r[1], "|", r[2])
