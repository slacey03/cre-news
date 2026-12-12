"""Probe: check the Market Pulse views (aggregates only)."""
import os, sys, json, time
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
conn = connect()
t = time.time()
rows = conn.execute("select grp, sum(projects), sum(sqft)::bigint, sum(sqft_n), sum(units)::bigint, sum(units_n) from project_pulse_state group by 1 order by 2 desc").fetchall()
print(f"T statewide 12 months ({time.time()-t:.2f}s):"); [print("T  ", r) for r in rows]
for r in conn.execute("select month, sum(projects) from project_pulse_state group by 1 order by 1"): print("T month:", r)
for r in conn.execute("select grp, units from pulse_projects where units is not null order by units desc limit 6"): print("T big units:", r)
for r in conn.execute("select grp, sqft from pulse_projects where sqft is not null order by sqft desc limit 6"): print("T big sqft:", r)
def as_role(role, claims, q):
    conn.execute("begin"); conn.execute(f"set local role {role}")
    conn.execute("select set_config('request.jwt.claims', %s, true)", (json.dumps(claims),))
    try: n = conn.execute(q).fetchone()
    except Exception as e: n = "refused: " + str(e)[:80]
    conn.execute("rollback"); return n
owner = conn.execute("""select u.id, u.email from auth.users u join members m on m.email_hash = encode(sha256(convert_to(lower(u.email),'UTF8')),'hex')
                        where m.note ilike '%(owner)%' limit 1""").fetchone()
mem = {"sub": str(owner[0]), "role": "authenticated", "email": owner[1]}
print("T member Lehigh:", as_role("authenticated", mem, "select sum(projects), sum(units)::int, sum(sqft)::bigint from project_pulse_county where county='Lehigh'"))
print("T public county view:", as_role("anon", {"role": "anon"}, "select count(*) from project_pulse_county"))
print("T public statewide view:", as_role("anon", {"role": "anon"}, "select count(*) from project_pulse_state"))
print("T public raw view:", as_role("anon", {"role": "anon"}, "select count(*) from pulse_projects"))
print("T non-member county view:", as_role("authenticated", {"sub": "00000000-0000-0000-0000-000000000000", "role": "authenticated", "email": "x@example.com"}, "select count(*) from project_pulse_county"))
