import sys, collections, random
sys.path.insert(0, "tools")
from db import connect
import addr, county_points as cp
c = connect()
cp.refresh(c, force=["berks"])
print("META", c.execute("select county, n, loaded_at from address_points_meta order by 1").fetchall())
county_of = {k: (v or "").lower() for k, v in c.execute("select key, county from municipalities").fetchall()}
rows = c.execute("select id, address, municipality, municipality_key, lat, lon, name from pipeline where address is not null").fetchall()
items, info = {}, {}
for pid, a, muni, mkey, lat, lon, name in rows:
    parsed = addr.parse(a)
    town = (addr.town_names(muni) or [""])[0]
    if not parsed or not town: continue
    items[pid] = dict(parsed=parsed, muni=muni or town, county=county_of.get(mkey, "").replace(" county", "").strip())
    info[pid] = (a, muni, lat, lon, name)
res = cp.match(c, items)
print("STATUS", collections.Counter(r["status"] for r in res.values()))
moved, dropped, added, same = [], [], [], 0
for pid, r in res.items():
    a, muni, lat, lon, name = info[pid]
    if r["status"] == "county":
        if lat is None: added.append(pid)
        elif cp._dist_m((lat, lon), (r["lat"], r["lon"])) > 30: moved.append((cp._dist_m((lat, lon), (r["lat"], r["lon"])), pid))
        else: same += 1
    elif lat is not None: dropped.append(pid)
print(f"SUMMARY checked={len(res)} same={same} moved={len(moved)} added={len(added)} dropped={len(dropped)}")
moved.sort(reverse=True)
print("MOVEDDIST", [round(d) for d, _ in moved[::max(1, len(moved)//20)]])
for d, pid in moved[:8] + random.sample(moved, min(6, len(moved))):
    a, muni, lat, lon, name = info[pid]; r = res[pid]
    print(f"MOVED {round(d)}m | {a} | {muni} | census {lat:.5f},{lon:.5f} -> county {r['lat']:.5f},{r['lon']:.5f}")
for pid in random.sample(dropped, min(15, len(dropped))):
    a, muni, lat, lon, name = info[pid]; print(f"DROP {res[pid]['status']} | {a} | {muni}")
for pid in random.sample(added, min(6, len(added))):
    a, muni, *_ = info[pid]; print(f"ADD | {a} | {muni}")
imp = [pid for pid, v in info.items() if "7660 imperial" in (v[0] or "").lower()]
for pid in imp: print("IMPERIAL", info[pid], res.get(pid))
