"""Export DEP's Chapter 102 conservation-district reports for one quarter, statewide (all regions, all counties)."""
import csv, io, re, collections, requests, html
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA
ROOT = "http://cedatareporting.pa.gov/Reportserver?"
REG = ["155", "162", "181", "196", "229", "580"]
for rp in ["/Public/DEP/CCD/SSRS/102_Project", "/Public/DEP/CCD/SSRS/Chapter_102_all"]:
    q = "".join(f"&P_ORG_SEQ_NUM={x}" for x in REG) + "&P_COUNTY:isnull=true&P_STATE_IND:isnull=true&P_BEGIN_DATE=2026-07-01&P_END_DATE=2026-09-30"
    e = S.get(ROOT + rp + q + "&rs:Format=CSV", timeout=300); t = e.content.decode("utf-8-sig", "ignore")
    if e.status_code != 200:
        m = re.search(r"<li>(.*?)</li>", t, re.S); print("EXPORT", rp, e.status_code, m and re.sub('<[^>]+>', '', html.unescape(m.group(1)))[:300]); continue
    rows = list(csv.reader(io.StringIO(t))); print("EXPORT", rp, "OK", len(rows), "rows,", len(e.content), "bytes")
    for x in rows[:10]: print("   ", x[:30])
    hdr = rows[0]; data = [dict(zip(hdr, x)) for x in rows[1:] if len(x) == len(hdr)]
    for k in hdr:
        c = collections.Counter(d[k] for d in data); print(f"    col {k!r}: {len(c)} distinct e.g. {[x for x,_ in c.most_common(3)]}")
