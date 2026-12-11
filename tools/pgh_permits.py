"""
Pittsburgh: development permits from the City's open data (Western Pennsylvania Regional Data Center, PLI Permits).

Kept: new construction of any kind; commercial alterations/additions valued at $250,000 or more; plan review meetings
(a project's first sit-down with the City, months before a permit); land operations (grading/site work) permits.
Rows go into pgh_permits; tools/link_projects.py turns them into projects. Small single-family work is marked
'residential minor' there, the same way as everywhere else.

No AI is used: the data arrives structured. Source: data.wprdc.org CKAN datastore API (public; its robots.txt invites
API use from code). One query per run.
"""
import os, sys, time
from datetime import date, timedelta

import requests
from psycopg.types.json import Jsonb

sys.path.insert(0, os.path.dirname(__file__))
from db import connect, run_ddl

UA = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
API = "https://data.wprdc.org/api/3/action/datastore_search_sql"
RESOURCE = "f4d1177a-f597-4c32-8cbf-7885f56253f6"   # PLI Permits
SINCE = (date.today() - timedelta(days=730)).isoformat()
MIN_COMMERCIAL = 250000
S = requests.Session(); S.headers["User-Agent"] = UA

SQL = """
create table if not exists pgh_permits (
  id text primary key, permit_type text, work_type text, description text, owner text, contractor text,
  commercial text, value numeric, issue_date date, parcel text, address text, neighborhood text, status text,
  lat double precision, lon double precision, raw jsonb, first_seen timestamptz default now(), updated_at timestamptz default now());
alter table pgh_permits enable row level security;
"""

QUERY = f"""
select * from "{RESOURCE}"
where issue_date >= '{SINCE}'
  and permit_type in ('Building & Development Application', 'BUILDING', 'Plan Review Meeting', 'Land Operations Permit')
  and (work_type ilike 'new%%'
       or permit_type in ('Plan Review Meeting', 'Land Operations Permit')
       or (commercial_or_residential ilike 'commercial%%'
           and coalesce(nullif(regexp_replace(total_project_value::text, '[^0-9.]', '', 'g'), '')::numeric, 0) >= {MIN_COMMERCIAL}))
"""


def num(v):
    try:
        return float(str(v).replace(",", "").replace("$", "")) if v not in (None, "", "None") else None
    except ValueError:
        return None


def main():
    for i in range(3):
        try:
            r = S.get(API, params={"sql": QUERY}, timeout=300)
            j = r.json()
            if not j.get("success"):
                raise RuntimeError(j.get("error"))
            recs = j["result"]["records"]
            break
        except Exception:
            if i == 2:
                raise
            time.sleep(30 * (i + 1))
    conn = connect()
    run_ddl(conn, SQL)
    rows = []
    for p in recs:
        p = {k: v for k, v in p.items() if k != "_full_text"}
        rows.append((p["permit_id"], p.get("permit_type"), p.get("work_type"), p.get("work_description"), p.get("owner_name"),
                     p.get("contractor_name"), p.get("commercial_or_residential"), num(p.get("total_project_value")),
                     str(p.get("issue_date"))[:10] if p.get("issue_date") else None, p.get("parcel_num"),
                     (p.get("address") or "").split(",")[0].strip() or None, p.get("neighborhood"), p.get("status"),
                     num(p.get("latitude")), num(p.get("longitude")), Jsonb(p)))
    with conn.transaction(), conn.cursor() as cur:
        cur.executemany("""insert into pgh_permits (id, permit_type, work_type, description, owner, contractor, commercial, value,
                issue_date, parcel, address, neighborhood, status, lat, lon, raw)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                on conflict (id) do update set description = excluded.description, owner = excluded.owner,
                  contractor = excluded.contractor, value = excluded.value, issue_date = excluded.issue_date,
                  status = excluded.status, raw = excluded.raw, updated_at = now()""", rows)
    print(f"Pittsburgh: {len(rows)} development permits since {SINCE}")


if __name__ == "__main__":
    main()
