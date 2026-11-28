"""Export DEP's county-conservation-district Chapter 102 reports (CSV) and show columns, size, dates and samples."""
import csv, io, re, collections, requests
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA
ROOT = "http://cedatareporting.pa.gov/Reportserver?"
for rep in ["/Public/DEP/CCD/SSRS/Chapter_102_all", "/Public/DEP/CCD/SSRS/102_Project", "/Public/DEP/CW/SSRS/WMS_Permitted_Facilities"]:
    v = S.get(ROOT + rep + "&rs:Command=Render", timeout=120)
    params = sorted(set(re.findall(r'id="[^"]*ParameterTable[^"]*"|name="ReportViewerControl\$ctl04\$ctl(\d+)\$[^"]*"', v.text)))[:10]
    labels = re.findall(r'<label[^>]*>(?:<span>)?([^<]{2,60})', v.text)[:20]
    print(f"\n===== {rep} viewer {v.status_code}; parameter labels: {labels}")
    e = S.get(ROOT + rep + "&rs:Format=CSV", timeout=300)
    t = e.content.decode("utf-8-sig", "ignore"); rows = list(csv.reader(io.StringIO(t)))
    print(f"  CSV {e.status_code} {len(e.content)} bytes, {len(rows)} rows")
    if not rows or rows[0][:1] == ["<html>"]:
        print("  ", t[:400]); continue
    hdr = rows[0]; data = [dict(zip(hdr, x)) for x in rows[1:] if len(x) == len(hdr)]
    print("  header:", hdr)
    for k in hdr:
        c = collections.Counter(d[k] for d in data)
        print(f"   {k!r}: {len(c)} distinct e.g. {[x for x,_ in c.most_common(3)]}")
    dk = [k for k in hdr if re.search(r"date|received|issued", k, re.I)]
    for k in dk:
        ds = sorted(d[k] for d in data if re.match(r"\d", d[k] or ""))
        print(f"   dates {k}: {ds[:1]}..{ds[-1:]} ({len(ds)})")
    for d in data[:4]: print("  SAMPLE", {k: v for k, v in d.items() if v}.__repr__()[:800])
