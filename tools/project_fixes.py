"""Lasting corrections to projects (data/project_fixes.json), re-applied after every nightly rebuild.

Use only for facts confirmed outside the township documents (e.g. a parcel location the owner pointed out and the
county parcel record confirms). Each fix finds its project by id, or by exact municipality + name if the id changed,
and sets only the listed columns.
"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
from db import connect

PATH = os.path.join(os.path.dirname(__file__), "..", "data", "project_fixes.json")
ALLOWED = {"name", "use", "address", "parcel", "category", "lat", "lon", "acres", "square_feet", "applicant", "owner"}


def apply(conn):
    try:
        fixes = json.load(open(PATH))
    except FileNotFoundError:
        return 0
    n = 0
    for f in fixes:
        cols = {k: v for k, v in (f.get("set") or {}).items() if k in ALLOWED}
        if not cols:
            continue
        row = conn.execute("select id from pipeline where id::text = %s", (f.get("id"),)).fetchone()
        if not row and f.get("match"):
            m = f["match"]
            row = conn.execute("select id from pipeline where municipality = %s and name in (%s, %s) order by last_seen desc limit 1",
                               (m.get("municipality"), m.get("name"), cols.get("name", m.get("name")))).fetchone()
        if not row:
            print(f"project fixes: no project for {f.get('id')} ({(f.get('match') or {}).get('name')})"); continue
        sets = ", ".join(f"{k} = %s" for k in cols)
        conn.execute(f"update pipeline set {sets} where id = %s", (*cols.values(), row[0]))
        n += 1
    conn.commit()
    print(f"project fixes: {n} applied")
    return n


if __name__ == "__main__":
    apply(connect())
