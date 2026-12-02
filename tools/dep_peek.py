"""Read-only: how many projects have a drive-through mentioned next to them in the source documents."""
import os, re, psycopg
DRIVE = re.compile(r"drive[\s\-]*(thru|through)|drive[\s\-]*up window|pick[\s\-]*up window", re.I)
with psycopg.connect(os.environ["SUPABASE_DB_URL"]) as c:
    docs = {i: b for i, b in c.execute("select id, body from documents where body ~* 'drive[[:space:]-]*(thru|through)'")}
    print("DOCS with drive-through text:", len(docs))
    rows = c.execute("select p.pipeline_id, p.document_id, coalesce(p.name,''), coalesce(p.address,'') from projects p where p.document_id = any(%s) and p.pipeline_id is not null", (list(docs),)).fetchall()
    hit = set()
    for pid, did, name, addr in rows:
        body = docs[did]
        keys = [k for k in (name[:28], addr[:22]) if len(k) >= 6]
        for k in keys:
            for m in re.finditer(re.escape(k), body, re.I):
                if DRIVE.search(body[max(0, m.start() - 700): m.end() + 900]):
                    hit.add(pid); break
            if pid in hit: break
    F = "concat_ws(' ', name, address, use, request)"
    already = {r[0] for r in c.execute(f"select id from pipeline where {F} ~* 'drive[[:space:]-]*(thru|through)'")}
    print("PROJECTS with drive-through near them in source docs:", len(hit), "| of those, searchable today:", len(hit & already))
    for r in c.execute("select municipality, name from pipeline where id = any(%s) and not (id = any(%s)) order by last_seen desc limit 15", (list(hit), list(already))):
        print("   ", r[0], "|", (r[1] or "")[:80])
