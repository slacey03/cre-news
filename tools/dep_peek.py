import sys
sys.path.insert(0, "tools")
from db import connect
c = connect()
for name, num, muni in [("hamilton", 1132, "allentown"), ("lehigh", 2300, "allentown"), ("tilghman", 4783, "south whitehall"), ("centre", 11, "easton"),
                        ("walnut", 325, "reading"), ("main", 191, "macungie"), ("eckert", 1500, "reading"), ("airport", 1872, "hanover"), ("chestnut", 1449, "emmaus")]:
    near = c.execute("""select county, muni, num, dir, name, suf from address_points where name = %s and muni = %s and num ~ '^[0-9]+$'
                        and abs(num::int - %s) <= 12 order by abs(num::int - %s) limit 6""", (name, muni, num, num)).fetchall()
    print("NEAR", name, num, muni, "->", [f"{r[2]} {r[3] or ''} {r[4]} {r[5] or ''}" for r in near])
