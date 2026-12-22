"""Project ledger: the owner's private, permanent record of who was behind each development.

The project list (pipeline) is rebuilt after every update and only looks back 24 months, so years from now a project
could age out or have its details replaced. This keeps a lasting copy for the owner's own reference:

  record  - after each update, one row per project; a new row only when its people or status change, so earlier
            owners, applicants and firms are never overwritten. last_seen on the newest row is kept current.
  export  - a spreadsheet of the whole ledger (Current + Changes sheets) emailed to the owner's address only.

Private: project_ledger has row level security on and no policies (db/access.sql), so neither the website nor members
can read it; it is never written into this public repository. Same rules as "Who's behind it": names as filed,
no home addresses, nothing guessed. Logs print counts only, never names.

  python tools/ledger.py record
  python tools/ledger.py export
"""
import base64, hashlib, io, json, os, re, sys, urllib.request
from datetime import date
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

DDL = """
create table if not exists project_ledger (
  id bigserial primary key, project_key text not null, pipeline_id text, municipality text, county text,
  name text, address text, parcel text, plan_numbers text[], category text, stage text, status text,
  owner text, applicant text, applicant_engineer text, township_engineer text, attorney text,
  first_seen date, last_seen date, source_url text, fingerprint text not null, recorded_at timestamptz default now());
create index if not exists project_ledger_key on project_ledger (project_key, recorded_at desc);
alter table project_ledger enable row level security;
revoke all on project_ledger from anon, authenticated;
"""
# the only address the export may go to (sha256 of the owner's test address; the address itself is not stored here)
OWNER_TO_HASH = "05eb1d5eeff45c863f1b9a25799520d8c0a3c630167b4c47bc710e9c0e496b52"
TRACKED = ("name", "address", "parcel", "category", "stage", "status", "owner", "applicant",
           "applicant_engineer", "township_engineer", "attorney")


def project_key(r):
    """Stays the same across rebuilds: town plus parcel, else street address, else plan number, else the record id."""
    m = r["municipality_key"] or ""
    parcel = re.sub(r"[^0-9a-z]", "", (r["parcel"] or "").lower())
    if len(parcel) >= 5:
        return f"{m}|p:{parcel}"
    addr = re.sub(r"[^0-9a-z ]", "", (r["address"] or "").lower()).strip()
    if re.match(r"\d", addr):
        return f"{m}|a:{re.sub(r' +', ' ', addr)}"
    plans = r["plan_numbers"] or []
    if plans:
        return f"{m}|n:{sorted(plans)[0].lower()}"
    return f"{m}|id:{r['id']}"


def firm(role):
    if not isinstance(role, dict):
        return None
    f, p = (role.get("firm") or "").strip(), (role.get("person") or "").strip()
    return f"{f} ({p})" if f and p else (f or p or None)


def who(role):
    if not isinstance(role, dict):
        return None
    return (role.get("name") or "").strip() or None


def record(conn):
    conn.execute(DDL); conn.commit()
    rows = conn.execute("""
      select p.id, p.municipality_key, p.municipality, p.county, p.name, p.address, p.parcel, p.plan_numbers, p.category,
             p.stage, p.status, p.owner, p.applicant, p.first_seen, p.last_seen, p.timeline, pp.data
      from pipeline p left join project_parties pp on pp.pipeline_id = p.id""").fetchall()
    cols = ("id", "municipality_key", "municipality", "county", "name", "address", "parcel", "plan_numbers", "category",
            "stage", "status", "owner", "applicant", "first_seen", "last_seen", "timeline", "data")
    latest = {k: (i, fp) for k, i, fp in conn.execute(
        "select distinct on (project_key) project_key, id, fingerprint from project_ledger order by project_key, recorded_at desc, id desc")}
    new, touched, seen = [], [], set()
    for row in rows:
        r = dict(zip(cols, row))
        d = r["data"] or {}
        rec = dict(pipeline_id=r["id"], municipality=r["municipality"], county=r["county"], name=r["name"],
                   address=r["address"], parcel=r["parcel"], plan_numbers=r["plan_numbers"] or [], category=r["category"],
                   stage=r["stage"], status=r["status"],
                   owner=who(d.get("owner")) or r["owner"], applicant=who(d.get("applicant")) or r["applicant"],
                   applicant_engineer=firm(d.get("applicant_engineer")), township_engineer=firm(d.get("township_engineer")),
                   attorney=firm(d.get("attorney")), first_seen=r["first_seen"], last_seen=r["last_seen"])
        tl = [t for t in (r["timeline"] or []) if isinstance(t, dict) and (t.get("url") or t.get("source_page"))]
        rec["source_url"] = (tl[-1].get("url") or tl[-1].get("source_page")) if tl else None
        key = project_key(r)
        if key in seen:          # two records on one parcel in one rebuild: keep the first, the next run sees the other
            continue
        seen.add(key)
        fp = hashlib.sha256(json.dumps([str(rec[k] or "").strip().lower() for k in TRACKED]).encode()).hexdigest()[:24]
        if key in latest and latest[key][1] == fp:
            touched.append((rec["last_seen"], rec["first_seen"], rec["source_url"], rec["pipeline_id"], latest[key][0]))
        else:
            new.append((key, rec["pipeline_id"], rec["municipality"], rec["county"], rec["name"], rec["address"],
                        rec["parcel"], rec["plan_numbers"], rec["category"], rec["stage"], rec["status"], rec["owner"],
                        rec["applicant"], rec["applicant_engineer"], rec["township_engineer"], rec["attorney"],
                        rec["first_seen"], rec["last_seen"], rec["source_url"], fp))
    with conn.transaction(), conn.cursor() as cur:
        cur.executemany("""insert into project_ledger (project_key, pipeline_id, municipality, county, name, address, parcel,
              plan_numbers, category, stage, status, owner, applicant, applicant_engineer, township_engineer, attorney,
              first_seen, last_seen, source_url, fingerprint) values (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""", new)
        cur.executemany("""update project_ledger set last_seen = greatest(coalesce(last_seen, %s), %s),
              first_seen = least(coalesce(first_seen, %s), %s), source_url = coalesce(%s, source_url), pipeline_id = %s
              where id = %s""", [(a, a, b, b, c, p, i) for a, b, c, p, i in touched])
    conn.commit()   # the select above opened a transaction, so the block above was only a savepoint: make it stick
    total = conn.execute("select count(*), count(distinct project_key) from project_ledger").fetchone()
    print(f"ledger: {len(new)} new or changed rows, {len(touched)} unchanged projects kept current; "
          f"{total[0]} rows covering {total[1]} projects")


def export(conn):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    to = conn.execute("""select email from auth.users where encode(sha256(lower(email)::bytea), 'hex') = %s limit 1""",
                      (OWNER_TO_HASH,)).fetchone()
    key = os.environ.get("RESEND_API_KEY", "").strip()
    if not to or not key:
        sys.exit("ledger export: owner address or RESEND_API_KEY not found; nothing sent")
    if not conn.execute("select 1 from project_ledger limit 1").fetchone():
        sys.exit("ledger export: the ledger is empty; nothing sent")
    head = ["Municipality", "County", "Project", "Address", "Parcel", "Plan / case #", "Category", "Stage", "Status",
            "Owner", "Applicant", "Applicant's engineer", "Township engineer", "Attorney", "First seen", "Last seen",
            "Source", "Recorded"]
    sel = """municipality, county, name, address, parcel, array_to_string(plan_numbers, ', '), category, stage, status,
             owner, applicant, applicant_engineer, township_engineer, attorney, first_seen, last_seen, source_url,
             recorded_at::date"""
    current = conn.execute(f"""with cur as (select distinct on (project_key) * from project_ledger
                                            order by project_key, recorded_at desc, id desc)
                               select {sel} from cur order by county, municipality, name""").fetchall()
    changes = conn.execute(f"""select {sel} from project_ledger where project_key in
                                 (select project_key from project_ledger group by 1 having count(*) > 1)
                               order by county, municipality, project_key, recorded_at""").fetchall()
    wb = Workbook()
    for title, data in (("Current", current), ("Changes", changes)):
        ws = wb.active if title == "Current" else wb.create_sheet(title)
        ws.title = title
        ws.append(head)
        for c in ws[1]:
            c.font = Font(bold=True)
        for r in data:
            ws.append(list(r))
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        for col, w in zip("ABCDEFGHIJKLMNOPQR", (22, 14, 34, 30, 16, 18, 16, 18, 14, 28, 28, 30, 28, 26, 11, 11, 40, 11)):
            ws.column_dimensions[col].width = w
    buf = io.BytesIO(); wb.save(buf)
    name = f"ZoningTrack project ledger {date.today().isoformat()}.xlsx"
    payload = {"from": "ZoningTrack <alerts@zoningtrack.com>", "to": [to[0]], "subject": f"Your project ledger, {date.today():%b %-d, %Y}",
               "html": f"<p>Your private ZoningTrack project ledger is attached: {len(current):,} projects on the Current sheet, "
                       f"and every earlier owner, applicant or firm on the Changes sheet.</p><p>Not shared with anyone else.</p>",
               "attachments": [{"filename": name, "content": base64.b64encode(buf.getvalue()).decode()}]}
    req = urllib.request.Request("https://api.resend.com/emails", data=json.dumps(payload).encode(),
                                 headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json",
                                          "User-Agent": "zoningtrack-ledger"})
    urllib.request.urlopen(req, timeout=120).read()
    print(f"ledger export: {len(current)} projects, {len(changes)} change rows, {len(buf.getvalue()) / 1e6:.1f} MB, sent to the owner")


if __name__ == "__main__":
    mode = (sys.argv[1:] or ["record"])[0]
    c = connect()
    record(c) if mode == "record" else export(c) if mode == "export" else sys.exit("mode: record | export")
