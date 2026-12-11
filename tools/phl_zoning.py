"""
Philadelphia: Zoning Board of Adjustment cases and zoning permits, from the City's open data (OpenDataPhilly / Carto).

Philadelphia doesn't post development agendas the way townships do; the City publishes the records themselves:
  - appeals: every ZBA case (variance, special exception, appeal of a zoning decision) with address, parcel, owner,
    appellant, grounds, hearing date and decision. L&I violation appeals (LIRB/BBS) are left out: not development.
  - permits: zoning permits for new construction, additions, floor-area changes, lot-line changes with new development,
    and changes of use: commercial work, and residential only when multifamily or mixed use.
Rows go into phl_zoning; tools/link_projects.py turns them into projects (a ZBA case and the zoning permit it concerns
share the permit number, so they become one project with both steps on its timeline).

No AI is used: the data arrives structured. Source: phl.carto.com SQL API (public, no key); one request per query.
"""
import os, sys, time
from datetime import date, timedelta

import requests
from psycopg.types.json import Jsonb

sys.path.insert(0, os.path.dirname(__file__))
from db import connect, run_ddl

UA = "ZoningTrack (+https://zoningtrack.com; hello@zoningtrack.com)"
API = "https://phl.carto.com/api/v2/sql"
SINCE = (date.today() - timedelta(days=730)).isoformat()   # 24 months of history, like the rest of ZoningTrack
S = requests.Session(); S.headers["User-Agent"] = UA

SQL = """
create table if not exists phl_zoning (
  id text primary key, source text, number text, related_permit text, address text, zip text, parcel text, opa_account text,
  owner text, applicant text, kind text, description text, event_date date, status text, decision text,
  commercial text, lat double precision, lon double precision, raw jsonb, first_seen timestamptz default now(),
  updated_at timestamptz default now());
alter table phl_zoning enable row level security;
"""

APPEALS = f"""
select appealnumber, relatedpermit, address, zip, parcel_id_num, opa_account_num, opa_owner, primaryappellant, appealtype,
       applicationtype, appealgrounds, scheduleddate, createddate, completeddate, appealstatus, decision, meetingresult,
       st_y(the_geom) as lat, st_x(the_geom) as lon
from appeals
where appealtype ilike 'ZBA%%' and coalesce(scheduleddate, createddate) >= '{SINCE}'
"""
PERMITS = f"""
select permitnumber, address, zip, parcel_id_num, opa_account_num, opa_owner, contractorname, typeofwork, approvedscopeofwork,
       permitissuedate, status, commercialorresidential, st_y(the_geom) as lat, st_x(the_geom) as lon
from permits
where permitdescription ilike '%%zoning%%' and permitissuedate >= '{SINCE}'
  and typeofwork in ('New construction, addition, GFA change', 'Combined Lot Line Relocation and New Development', 'Change of Use')
  -- commercial work, or residential that is multifamily / mixed use (single-family rowhome builds would bury the rest)
  and (commercialorresidential ilike 'commercial%%'
       or approvedscopeofwork ~* '(multi[- ]?family|mixed[- ]use|apartment|\\m([3-9]|[1-9][0-9]+)\\M[ -]*(dwelling |residential )?units)')
"""


def rows(sql):
    for i in range(3):
        try:
            r = S.post(API, data={"q": sql}, timeout=300)
            r.raise_for_status()
            j = r.json()
            if "error" in j:
                raise RuntimeError(j["error"])
            return j["rows"]
        except Exception:
            if i == 2:
                raise
            time.sleep(30 * (i + 1))


def d(v):
    return str(v)[:10] if v else None


def main():
    conn = connect()
    run_ddl(conn, SQL)
    recs = []
    for a in rows(APPEALS):
        when = d(a["scheduleddate"]) or d(a["createddate"])
        recs.append((f"zba:{a['appealnumber']}", "zba", a["appealnumber"], a["relatedpermit"], a["address"], a["zip"],
                     a["parcel_id_num"], a["opa_account_num"], a["opa_owner"], a["primaryappellant"], a["appealtype"],
                     a["appealgrounds"], when, a["appealstatus"], a["decision"] or a["meetingresult"], None,
                     a["lat"], a["lon"], Jsonb(a)))
    na = len(recs)
    for p in rows(PERMITS):
        recs.append((f"permit:{p['permitnumber']}", "permit", p["permitnumber"], None, p["address"], p["zip"],
                     p["parcel_id_num"], p["opa_account_num"], p["opa_owner"], p["contractorname"], p["typeofwork"],
                     p["approvedscopeofwork"], d(p["permitissuedate"]), p["status"], None, p["commercialorresidential"],
                     p["lat"], p["lon"], Jsonb(p)))
    with conn.transaction(), conn.cursor() as cur:
        cur.executemany("""insert into phl_zoning (id, source, number, related_permit, address, zip, parcel, opa_account, owner, applicant,
                kind, description, event_date, status, decision, commercial, lat, lon, raw)
                values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                on conflict (id) do update set related_permit = excluded.related_permit, owner = excluded.owner,
                  applicant = excluded.applicant, description = excluded.description, event_date = excluded.event_date,
                  status = excluded.status, decision = excluded.decision, lat = excluded.lat, lon = excluded.lon,
                  raw = excluded.raw, updated_at = now()""", recs)
    print(f"Philadelphia: {na} zoning board cases and {len(recs) - na} zoning permits since {SINCE}")


if __name__ == "__main__":
    main()
