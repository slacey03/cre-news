"""
County address points: the official 911 / assessment address records for Lehigh, Northampton and Berks, used to put
map pins on the exact lot.

Sources (public county GIS services):
  Lehigh       county parcel layer (monthly), site address + parcel lat/long        services1.arcgis.com/XWDNR4PQlDQwrRCL
  Northampton  county 911 address points ("Address Pts")                             gis.northamptoncounty.org
  Berks        county 911 site structure address points (via PASDA)                  services.pasda.psu.edu

Rule: a project gets a pin only when its house number and street name are identical to a county record in the same
municipality (direction and street type must agree when both state them), and every matching record sits within
150 m of the others. Anything else gets no pin: no street-range estimates, no nearby guesses.

The county files are copied into the address_points table and refreshed weekly, so each run doesn't re-download them.
"""
import io, json, math, os, re, sys, time
from datetime import datetime, timedelta, timezone

import requests

sys.path.insert(0, os.path.dirname(__file__))
import addr
from db import run_ddl

COUNTIES = ("lehigh", "northampton", "berks")
REFRESH = timedelta(days=7)
SPREAD_M = 150
UA = {"User-Agent": "ZoningTrack map pins (zoningtrack.com)"}

LEHIGH = "https://services1.arcgis.com/XWDNR4PQlDQwrRCL/ArcGIS/rest/services/ATestParcel/FeatureServer/0"
LEHIGH_MUNIS = "https://services.pasda.psu.edu/server/rest/services/pasda/LehighCounty/MapServer/4"
NORTHAMPTON = "https://gis.northamptoncounty.org/arcgisweb/rest/services/Assessment_Services/Land_Records_LGM/MapServer/6"
BERKS = "https://services.pasda.psu.edu/server/rest/services/pasda/BerksCounty/MapServer/0"

SETUP = """
create table if not exists address_points (
  county text not null, muni text not null, num text not null, dir text, name text not null, suf text,
  lat double precision not null, lon double precision not null);
create index if not exists address_points_name_idx on address_points (name, num);
alter table address_points enable row level security;
create table if not exists address_points_meta (county text primary key, loaded_at timestamptz, n int, source text);
alter table address_points_meta enable row level security;
"""


def muni_id(name):
    """'City of Bethlehem' / 'BETHLEHEM CITY' -> 'bethlehem'; 'Bethlehem Township' / 'BETHLEHEM TWP' -> 'bethlehem twp'.
    Bethlehem is the only city/township pair sharing a name in these counties, so 'twp' is kept only there."""
    s = re.sub(r"\(.*?\)", " ", (name or "").lower())
    s = re.sub(r"[^a-z ()]", " ", s)
    s = re.sub(r"\bsaint\b", "st", s)
    s = re.sub(r"\b(city of|city|borough|boro)\b", " ", s)
    s = re.sub(r"\b(township|twp)\b\.?", " twp ", s)
    s = " ".join(s.split())
    if s.endswith(" twp") and s != "bethlehem twp":
        s = s[:-4]
    return s


def _pages(url, fields, extra=None, page=1000):
    """All rows of an ArcGIS layer, politely, in OBJECTID order."""
    out, offset = [], 0
    while True:
        params = {"f": "json", "where": "1=1", "outFields": fields, "orderByFields": "OBJECTID",
                  "resultOffset": offset, "resultRecordCount": page, **(extra or {})}
        for attempt in range(4):
            try:
                r = requests.get(url + "/query", params=params, headers=UA, timeout=120)
                data = r.json()
                if "features" in data:
                    break
                raise ValueError(str(data)[:200])
            except Exception as e:
                if attempt == 3:
                    raise
                print(f"    page {offset} retry: {e}"); time.sleep(10 * (attempt + 1))
        feats = data["features"]
        out += feats
        if not feats or (len(feats) < page and not data.get("exceededTransferLimit")):
            return out
        offset += len(feats)
        time.sleep(0.3)


def _count(url):
    return requests.get(url + "/query", params={"f": "json", "where": "1=1", "returnCountOnly": "true"},
                        headers=UA, timeout=60).json()["count"]


def _ordinal(m):
    n = int(m.group(2))
    suf = "th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")
    return f"{m.group(1)}{n}{suf}"


UNREAD = {}


def _rows(county, muni, address, lat, lon, extra_nums=()):
    """county record -> address_points rows (one per house number the record carries)."""
    # Berks writes numbered streets as '400 N 10 ST': read the street number as '10th'
    address = re.sub(r"^(\d+[A-Za-z]?\s+(?:[NSEW]\s+)?)(\d{1,3})(?=\s+[A-Za-z])", _ordinal, address.strip())
    if lat is None or lon is None or not (39 < lat < 43 and -81 < lon < -74):
        return []
    parsed = addr.parse(address)
    if not parsed:
        UNREAD[county] = UNREAD.get(county, 0) + 1
        return []
    rows = [(county, muni, p[0], p[1], p[2], p[3], lat, lon) for p in parsed]
    p0 = parsed[0]
    for n in extra_nums:
        rows.append((county, muni, n, p0[1], p0[2], p0[3], lat, lon))
    return rows


def fetch_lehigh():
    codes = {f["attributes"]["MUNI_NUM"]: f["attributes"]["MUNI_NAME"]
             for f in requests.get(LEHIGH_MUNIS + "/query", params={"f": "json", "where": "1=1", "outFields": "MUNI_NAME,MUNI_NUM",
                                                                    "returnGeometry": "false"}, headers=UA, timeout=60).json()["features"]}
    if len(codes) < 20:
        raise ValueError(f"Lehigh municipality codes incomplete ({len(codes)})")
    feats = _pages(LEHIGH, "DIST,LONUM,HINUM,ADDRESS,LAT,LONG", {"returnGeometry": "false"})
    rows = []
    for f in feats:
        a = f["attributes"]
        muni = codes.get((a.get("DIST") or "").strip())
        address = (a.get("ADDRESS") or "").strip()
        if not muni or not address or not re.match(r"\d", address):
            continue
        extra = []
        lo, hi = (a.get("LONUM") or "").strip(), (a.get("HINUM") or "").strip()
        if lo.isdigit() and hi.isdigit() and 0 < int(hi) - int(lo) <= 200:   # '100-120 Main St': the in-between numbers on the same side
            extra = [str(n) for n in range(int(lo) + 2, int(hi) + 1, 2)]
        rows += _rows("lehigh", muni_id(muni), address, a.get("LAT"), a.get("LONG"), extra)
    return rows, len(feats)


def fetch_northampton():
    feats = _pages(NORTHAMPTON, "HouseNumber,PreDirectional,StreetName,PostType,Muni", {"outSR": 4326})
    rows = []
    for f in feats:
        a, g = f["attributes"], f.get("geometry") or {}
        parts = [a.get("HouseNumber"), a.get("PreDirectional"), a.get("StreetName"), a.get("PostType")]
        rows += _rows("northampton", muni_id(a.get("Muni")), " ".join(p.strip() for p in parts if p and p.strip()), g.get("y"), g.get("x"))
    return rows, len(feats)


def fetch_berks():
    feats = _pages(BERKS, "BLDG_NUM,ST_PREFIX,ST_PRETYPE,ST_NAME,ST_TYPE,MUNI,LAT,LONG", {"returnGeometry": "false"}, page=2000)
    rows = []
    for f in feats:
        a = f["attributes"]
        parts = [a.get("BLDG_NUM"), a.get("ST_PREFIX"), a.get("ST_PRETYPE"), a.get("ST_NAME"), a.get("ST_TYPE")]
        rows += _rows("berks", muni_id(a.get("MUNI")), " ".join(p.strip() for p in parts if p and p.strip()), a.get("LAT"), a.get("LONG"))
    return rows, len(feats)


FETCH = {"lehigh": (fetch_lehigh, LEHIGH), "northampton": (fetch_northampton, NORTHAMPTON), "berks": (fetch_berks, BERKS)}


def refresh(conn, force=()):
    """Reload any county file older than a week. A failed or short download keeps the previous copy."""
    run_ddl(conn, SETUP)
    meta = dict(conn.execute("select county, loaded_at from address_points_meta").fetchall())
    now = datetime.now(timezone.utc)
    for county in COUNTIES:
        if county not in force and meta.get(county) and now - meta[county] < REFRESH:
            continue
        fn, url = FETCH[county]
        try:
            expected = _count(url)
            rows, got = fn()
        except Exception as e:
            print(f"  {county} address points: download failed, keeping previous copy ({str(e)[:160]})"); continue
        if got < 0.95 * expected or not rows:
            print(f"  {county} address points: got {got} of {expected} records, keeping previous copy"); continue
        with conn.transaction():
            conn.execute("delete from address_points where county = %s", (county,))
            with conn.cursor() as cur, cur.copy("copy address_points (county, muni, num, dir, name, suf, lat, lon) from stdin") as cp:
                for r in rows:
                    cp.write_row(r)
            conn.execute("""insert into address_points_meta (county, loaded_at, n, source) values (%s, now(), %s, %s)
                            on conflict (county) do update set loaded_at = now(), n = excluded.n, source = excluded.source""",
                         (county, len(rows), url))
        conn.commit()
        print(f"  {county} address points: {got} county records -> {len(rows)} address rows ({UNREAD.get(county, 0)} records unreadable)")


def _dist_m(a, b):
    dy = (a[0] - b[0]) * 111_320
    dx = (a[1] - b[1]) * 111_320 * math.cos(math.radians(a[0]))
    return math.hypot(dx, dy)


def match(conn, items):
    """items: {key: dict(parsed=[(num, dir, name, suf)], muni=name, county='lehigh'|...|other)}
    -> {key: dict(status, lat, lon, county)} for every item the county data covers.
    status: 'county' (pinned), 'no county match', 'ambiguous'. Items outside the three counties are left out."""
    names = sorted({p[2] for it in items.values() for p in it["parsed"]})
    by = {}
    munis = {c: set() for c in COUNTIES}
    for c, m in conn.execute("select distinct county, muni from address_points").fetchall():
        munis[c].add(m)
    if names:
        for c, m, num, d, name, suf, lat, lon in conn.execute(
                "select county, muni, num, dir, name, suf, lat, lon from address_points where name = any(%s)", (names,)).fetchall():
            by.setdefault((name, num), []).append((c, m, (num, d, name, suf), (lat, lon)))
    out = {}
    for k, it in items.items():
        mid = muni_id(it["muni"])
        listed = [c for c in COUNTIES if c in (it["county"] or "")]
        if it["county"] and not listed:
            continue                              # another county: not covered here
        home = it["county"] if it["county"] in COUNTIES else None
        if home and mid in munis[home]:
            scope = [(home, mid)]
        else:
            scope = [(c, mid) for c in (listed or COUNTIES) if mid in munis[c]]
            if not scope:                         # county on file is wrong (e.g. Palmer Township filed under Lehigh)
                scope = [(c, mid) for c in COUNTIES if mid in munis[c]]
            if not scope and home and munis[home]:
                scope = [(home, None)]            # a village/place name, not a municipality: the whole county
        if not scope:
            continue                              # not covered by county data: leave to the fallback geocoder
        result = dict(status="no county match")
        for p in it["parsed"]:
            hits = [(c, loc) for c, m, q, loc in by.get((p[2], p[0]), [])
                    if (c, m) in scope or (c, None) in scope if addr.same(p, q)]
            if not hits:
                continue
            locs = [h[1] for h in hits]
            if max(_dist_m(a, b) for a in locs for b in locs) > SPREAD_M:
                result = dict(status="ambiguous"); continue
            lat = sum(l[0] for l in locs) / len(locs); lon = sum(l[1] for l in locs) / len(locs)
            result = dict(status="county", lat=lat, lon=lon, county=hits[0][0]); break
        out[k] = result
    return out


if __name__ == "__main__":
    from db import connect
    c = connect()
    refresh(c, force=[a for a in sys.argv[1:] if a in COUNTIES])
    print(c.execute("select county, n, loaded_at from address_points_meta order by 1").fetchall())
    test = {"imperial": dict(parsed=addr.parse("7660 Imperial Way"), muni="Upper Macungie Township", county="lehigh")}
    print("7660 Imperial Way:", match(c, test))
