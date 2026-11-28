"""List DEP's public report-server catalog (SSRS ListChildren) and flag reports that look like permits/authorizations,
then try a CSV export of the most promising ones and print their columns and a few construction stormwater rows."""
import csv, io, re, requests
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA
ROOT = "http://cedatareporting.pa.gov/Reportserver?"

def children(path):
    r = S.get(ROOT + path + "&rs:Command=ListChildren", timeout=60)
    out = []
    for href, name in re.findall(r'<A HREF="[^"]*\?([^"&]+)[^"]*">([^<]+)</A>', r.text, re.I):
        out.append(href.replace("%2f", "/").replace("%2F", "/").replace("+", " "))
    return out

seen, queue, reports = set(), ["/Public/DEP"], []
while queue and len(seen) < 400:
    p = queue.pop(0)
    if p in seen: continue
    seen.add(p)
    try: kids = children(p)
    except Exception as e: print("!", p, e); continue
    for k in kids:
        if k in seen or not k.startswith("/Public"): continue
        if re.search(r"/[A-Za-z0-9_ .-]+$", k) and "_" in k.rsplit("/", 1)[-1] or re.search(r"Report|RPT|rpt", k):
            reports.append(k)
        queue.append(k)
print("FOLDERS/ITEMS seen:", len(seen))
hits = [r for r in dict.fromkeys(reports) if re.search(r"permit|auth|storm|102|construct|erosion|ESCGP|NOI|application|issued|efacts|facilit", r, re.I)]
for r in dict.fromkeys(reports): print("REPORT", r)
print("HITS", len(hits))
for r in hits[:25]:
    try:
        e = S.get(ROOT + r + "&rs:Format=CSV", timeout=120)
        t = e.content.decode("utf-8-sig", "ignore"); rows = list(csv.reader(io.StringIO(t)))
        cons = [x for x in rows if re.search(r"PAG-?02|Chapter 102|construction", " ".join(x), re.I)]
        print(f"CSV {r}: status {e.status_code}, {len(rows)} rows, {len(cons)} construction rows; header {rows[0][:20] if rows else None}")
        for x in cons[:3]: print("   ", x[:16])
    except Exception as ex:
        print(f"CSV {r}: {ex}")
