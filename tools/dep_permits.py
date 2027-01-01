"""
PA DEP statewide permits: construction stormwater filings and county construction activity.

1. Filings: DEP's public NPDES/WQM reports (Applications Received with Comment Periods, and Final Actions) are exported
   as CSV each day. Chapter 102 (construction stormwater) individual permits are kept in `dep_filings`; project
   linking turns each into a project (or adds it to the timeline of a project already found in reviews or agendas).
2. Activity: DEP's county conservation district Chapter 102 program report gives, for every county and quarter, the
   construction permits processed and acres disturbed. Stored in `county_activity`; the public `county_activity_pulse`
   view feeds the dashboard's statewide panel (DEP publishes these figures openly).

No AI is used: the data arrives structured. Source: cedatareporting.pa.gov (robots.txt allows; 5 s between requests).
"""
import csv, hashlib, io, os, re, sys, time
from datetime import date, timedelta

import requests
from psycopg.types.json import Jsonb

sys.path.insert(0, os.path.dirname(__file__))
from db import connect

UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
ROOT = "http://cedatareporting.pa.gov/Reportserver?"
VIEW = "http://cedatareporting.pa.gov/Reportserver/Pages/ReportViewer.aspx?"
REGIONS = ["155", "162", "181", "196", "229", "580"]   # DEP's six regional offices
FIRST_QUARTER = date(2023, 1, 1)
S = requests.Session(); S.headers["User-Agent"] = UA

SQL = """
create table if not exists dep_filings (
  id text primary key, permit_no text, report text, permit_type text, application_type text, disposition text,
  facility text, applicant text, county text, municipality text, received date, posted date, comment_end date,
  final_action date, applicant_address text, region text, comment text, raw jsonb, first_seen timestamptz default now());
alter table dep_filings enable row level security;
create table if not exists county_activity (
  county text, quarter_end date, pag02_permits int, individual_permits int, disturbed_acres numeric, project_acres numeric,
  initial_plan_reviews int, collected_at timestamptz default now(), primary key (county, quarter_end));
alter table county_activity enable row level security;
-- Public: DEP publishes these county totals openly. Acreage that is wildly out of line with the county's own history
-- (over 8x its median quarter and over 3,000 acres, e.g. a mistyped 600,000) is shown as unknown rather than skewing totals.
drop view if exists county_activity_pulse;
create view county_activity_pulse as
  with med as (select county, percentile_cont(0.5) within group (order by disturbed_acres) as m from county_activity group by county)
  select a.county, a.quarter_end, a.pag02_permits, a.individual_permits,
         case when a.disturbed_acres > 3000 and a.disturbed_acres > 8 * greatest(med.m, 50) then null else a.disturbed_acres end as disturbed_acres,
         a.initial_plan_reviews
  from county_activity a join med using (county);
grant select on county_activity_pulse to anon, authenticated;
"""


def get(url):
    time.sleep(5)
    for i in range(3):
        try:
            r = S.get(url, timeout=300); r.raise_for_status(); return r
        except requests.RequestException:
            if i == 2: raise
            time.sleep(30 * (i + 1))


def csv_rows(report):
    try:
        t = get(ROOT + "/Public/DEP/CW/SSRS/" + report + "&rs:Format=CSV").content.decode("utf-8-sig", "ignore")
    except requests.RequestException as e:   # the state's report server has bad hours; the other report and the next run still go
        print(f"! {report} unavailable today: {str(e)[:120]}")
        return []
    return list(csv.DictReader(io.StringIO(t)))


def d(s):
    m = re.match(r"(\d{1,2})/(\d{1,2})/(\d{4})", s or "")
    return date(int(m.group(3)), int(m.group(1)), int(m.group(2))) if m else None


def filings(conn):
    rows = []
    apps, finals = csv_rows("WMS_Applications_NOIS"), csv_rows("WMS_Final_NPDES_WQM_Actions")
    # which permit types the reports carry (looking for PAG-02 general permit approvals; Dec 31, 2026)
    from collections import Counter
    for name, rs, col in (("applications", apps, "AUTH_TYPE"), ("final actions", finals, "PERMIT_TYPE")):
        print(f"{name}: " + "; ".join(f"{k or '?'} x{n}" for k, n in Counter(r.get(col, "") for r in rs).most_common(25)))
    for r in apps:
        if "chapter 102" not in r.get("AUTH_TYPE", "").lower():
            continue
        rows.append(dict(permit_no=r["APPLICATION_NO"], report="application", permit_type=r["AUTH_TYPE"],
                         application_type=r["APPLICATION_TYPE"], disposition="Applied", facility=r["FACILITY"],
                         applicant=r["APPLICANT_NAME"], county=r["COUNTY"], municipality=r["MUNICIPALITY"],
                         received=d(r["DATE_RECEIVED"]), posted=d(r["DATE_POSTED"]), comment_end=d(r["COMMENT_PERIOD_END_DATE"]),
                         final_action=None, applicant_address=r["APPLICANT_ADDRESS"], region=r["REGION"], comment=r.get("COMMENT"),
                         raw={k: v for k, v in r.items() if "PHONE" not in k and "EMAIL" not in k and "CONTACT" not in k}))
    for r in finals:
        if "chapter 102" not in r.get("PERMIT_TYPE", "").lower():
            continue
        rows.append(dict(permit_no=r["PERMIT_NO"], report="final", permit_type=r["PERMIT_TYPE"],
                         application_type=r["APPLICATION_TYPE"], disposition=r["DISPOSITION"], facility=r["FACILITY_NAME"],
                         applicant=r["PERMITTEE_NAME"], county=r["COUNTY"], municipality=r["MUNICIPALITY"],
                         received=None, posted=d(r["ANTICIPATED_PA_BULLETIN_DATE"]), comment_end=None,
                         final_action=d(r["DATE_OF_FINAL_ACTION"]), applicant_address=r["APPLICANT_ADDRESS"], region=r["DEP_OFFICE"],
                         comment=None, raw={k: v for k, v in r.items() if "PHONE" not in k and "EMAIL" not in k and "CONTACT" not in k}))
    new = 0
    for r in rows:
        key = f"{r['permit_no']}|{r['report']}|{r['application_type']}|{r['received'] or r['final_action']}"
        r["id"] = hashlib.md5(key.encode()).hexdigest()[:16]
        cur = conn.execute("""insert into dep_filings (id, permit_no, report, permit_type, application_type, disposition, facility, applicant,
                 county, municipality, received, posted, comment_end, final_action, applicant_address, region, comment, raw)
               values (%(id)s,%(permit_no)s,%(report)s,%(permit_type)s,%(application_type)s,%(disposition)s,%(facility)s,%(applicant)s,
                 %(county)s,%(municipality)s,%(received)s,%(posted)s,%(comment_end)s,%(final_action)s,%(applicant_address)s,%(region)s,
                 %(comment)s,%(rawj)s) on conflict (id) do nothing""", dict(r, rawj=Jsonb(r["raw"])))
        new += cur.rowcount
    conn.commit()
    print(f"DEP filings: {len(rows)} construction stormwater rows in today's reports, {new} new")


def quarters():
    q = FIRST_QUARTER
    last_complete = date(date.today().year, ((date.today().month - 1) // 3) * 3 + 1, 1) - timedelta(days=1)
    while True:
        end = (date(q.year + (q.month + 2) // 12, (q.month + 2) % 12 + 1, 1) - timedelta(days=1))
        if end > last_complete:
            return
        yield q, end
        q = end + timedelta(days=1)


def activity(conn):
    have = {r[0] for r in conn.execute("select distinct quarter_end from county_activity").fetchall()}
    todo = [(b, e) for b, e in quarters() if e not in have or e >= date.today() - timedelta(days=200)]  # refresh recent ones
    num = lambda v: float(re.sub(r"[^\d.]", "", v or "0") or 0)
    for b, e in todo:
        q = "".join(f"&P_ORG_SEQ_NUM={x}" for x in REGIONS) + f"&P_COUNTY:isnull=true&P_STATE_IND:isnull=true&P_BEGIN_DATE={b}&P_END_DATE={e}"
        t = get(ROOT + "/Public/DEP/CCD/SSRS/Chapter_102_all" + q + "&rs:Format=CSV").content.decode("utf-8-sig", "ignore")
        agg = {}
        for r in csv.DictReader(io.StringIO(t)):
            a = agg.setdefault(r["COUNTY"], [0, 0, 0.0, 0.0, 0])
            a[0] += num(r.get("PAG_02_GENERAL_PERMITS")); a[1] += num(r.get("NPDES_INDIVIDUAL_PERMITS"))
            a[2] += num(r.get("TOTAL_DISTURBED_ACRES")); a[3] += num(r.get("TOTAL_PROJECT_ACRES")); a[4] += num(r.get("INITIAL_PLAN_REVIEWS"))
        with conn.cursor() as cur:
            cur.executemany("""insert into county_activity (county, quarter_end, pag02_permits, individual_permits, disturbed_acres, project_acres,
                     initial_plan_reviews) values (%s,%s,%s,%s,%s,%s,%s) on conflict (county, quarter_end) do update set
                     pag02_permits=excluded.pag02_permits, individual_permits=excluded.individual_permits, disturbed_acres=excluded.disturbed_acres,
                     project_acres=excluded.project_acres, initial_plan_reviews=excluded.initial_plan_reviews, collected_at=now()""",
                            [(c, e, int(v[0]), int(v[1]), v[2], v[3], int(v[4])) for c, v in agg.items()])
        conn.commit()
        print(f"county activity {b}..{e}: {len(agg)} counties, {sum(v[2] for v in agg.values()):,.0f} acres disturbed")


if __name__ == "__main__":
    conn = connect(); conn.execute(SQL); conn.commit()
    filings(conn)
    activity(conn)
