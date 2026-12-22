"""Members' project list as one compressed file, so the dashboard loads it in one download instead of 37 database requests.

Runs after every job that rebuilds or re-pins projects (link_projects.py / geocode.py). Writes
members/pipeline.json.gz to a PRIVATE storage bucket: only signed-in members with ZoningTrack access can read it
(storage policy in db/access.sql), the same rule as the pipeline table itself. The dashboard falls back to reading
the table page by page if the file can't be read.

The columns are exactly the dashboard's list columns (SLIM in dashboard.html); keep the two in step.
"""
import gzip, os, sys, time
import requests
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

SLIM = ("id,municipality_key,municipality,county,name,address,parcel,plan_numbers,owner,applicant,zoning,use,size,acres,"
        "square_feet,category,stage,outcome,request,boards,first_seen,last_seen,mentions,news,news_first,status,lat,lon")
SB_URL = os.environ.get("SUPABASE_URL", "").rstrip("/")
SB_KEY = os.environ.get("SUPABASE_SERVICE_KEY", "")
BUCKET, PATH = "members", "pipeline.json.gz"


def main():
    if not SB_URL or not SB_KEY:
        print("list snapshot: SUPABASE_URL / SUPABASE_SERVICE_KEY missing, skipped"); return
    t = time.time()
    conn = connect()
    try:                               # lasting manual corrections, re-applied after each rebuild
        from project_fixes import apply
        apply(conn)
    except Exception as e:
        conn.rollback(); print('project fixes skipped:', e)
    # the same JSON the database's web API returns for these columns, newest activity first
    body = conn.execute(f"select coalesce(json_agg(x order by least(x.last_seen, current_date) desc nulls last, x.id), '[]')::text "
                        f"from (select {SLIM} from pipeline) x").fetchone()[0]
    data = gzip.compress(body.encode(), 6)
    try:   # Market Pulse totals (db/access.sql pulse_mv) follow the same updates
        conn.execute("refresh materialized view pulse_mv"); conn.commit()
    except Exception as e:
        conn.rollback(); print(f"pulse refresh skipped: {str(e)[:120]}")
    h = {"Authorization": f"Bearer {SB_KEY}", "apikey": SB_KEY}
    if requests.get(f"{SB_URL}/storage/v1/bucket/{BUCKET}", headers=h, timeout=30).status_code != 200:
        r = requests.post(f"{SB_URL}/storage/v1/bucket", headers=h, timeout=30,
                          json={"id": BUCKET, "name": BUCKET, "public": False, "file_size_limit": 50_000_000,
                                "allowed_mime_types": ["application/gzip"]})
        if r.status_code not in (200, 201) and "already exists" not in r.text:
            raise SystemExit(f"could not create storage bucket: {r.status_code} {r.text[:200]}")
    r = requests.post(f"{SB_URL}/storage/v1/object/{BUCKET}/{PATH}", data=data, timeout=120,
                      headers={**h, "Content-Type": "application/gzip", "x-upsert": "true", "cache-control": "no-cache"})
    if r.status_code not in (200, 201):
        raise SystemExit(f"list snapshot upload failed: {r.status_code} {r.text[:200]}")
    print(f"list snapshot: {len(body) / 1e6:.1f} MB of JSON, {len(data) / 1e6:.1f} MB compressed, {time.time() - t:.1f}s")


if __name__ == "__main__":
    main()
