"""Look inside DEP's three NPDES/WQM public-notice report exports (CSV): columns, row counts, date range, and how many
rows are construction stormwater (PAG-02 / individual construction NPDES), by county. One-off survey helper."""
import csv, io, re, sys, collections
import requests

UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
BASE = "http://cedatareporting.pa.gov/Reportserver?/Public/DEP/CW/SSRS/"
for rep in ["WMS_APP_NOI_NO_COM_PRD", "WMS_Applications_NOIS", "WMS_Final_NPDES_WQM_Actions"]:
    r = requests.get(BASE + rep + "&rs:Format=CSV", headers={"User-Agent": UA}, timeout=120)
    text = r.content.decode("utf-8-sig", "ignore")
    rows = list(csv.reader(io.StringIO(text)))
    print(f"\n===== {rep}: {len(rows)} lines, {len(r.content)} bytes")
    # SSRS CSV may hold several data regions; show the first few header-ish lines
    for i, row in enumerate(rows[:3]):
        print(f"  line{i}: {row[:30]}")
    hdr = rows[0]; data = [dict(zip(hdr, x)) for x in rows[1:] if len(x) == len(hdr)]
    blob = lambda d: " ".join(d.values())
    cons = [d for d in data if re.search(r"PAG-?0?2|construction|PAG02|NSC|earth disturb", blob(d), re.I)]
    print(f"  rows with matching header: {len(data)}; construction stormwater-looking rows: {len(cons)}")
    for k in hdr:
        vals = collections.Counter(d[k] for d in data)
        print(f"  col {k!r}: {len(vals)} distinct, e.g. {[v for v, _ in vals.most_common(4)]}")
    for d in cons[:6]:
        print("  SAMPLE", {k: v for k, v in d.items() if v}.__repr__()[:700])
    dates = sorted(v for d in data for k, v in d.items() if re.search(r"date", k, re.I) and re.match(r"\d", v or ""))
    print(f"  date values range: {dates[:1]} .. {dates[-1:]}")
    cc = collections.Counter(next((v for k, v in d.items() if re.search(r"county", k, re.I)), "?") for d in cons)
    print(f"  construction rows by county (top 15): {cc.most_common(15)}")
