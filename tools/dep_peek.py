"""Probe: spot-check recently saved plan sheets (read only)."""
import os, psycopg, re
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    rows = c.execute("""select s.document_id, s.page, s.score, s.label, left(regexp_replace(coalesce(s.text,''), '\\s+', ' ', 'g'), 160),
                               (select count(*) from plan_links l where l.document_id=s.document_id and l.page=s.page), s.created_at::date
                        from plan_sheets s where s.created_at > now() - interval '3 days' order by s.created_at desc limit 60""").fetchall()
    for r in rows: print("SH", r)
    print("recent links by project", c.execute("""select l.project_id, count(*) from plan_links l join plan_sheets s using(document_id,page)
        where s.created_at > now() - interval '3 days' group by 1""").fetchall())
