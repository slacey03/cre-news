"""Export DEP's Chapter 102 conservation-district reports for one quarter, statewide, and show what they hold."""
import csv, io, re, collections, requests, html
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA
ROOT = "http://cedatareporting.pa.gov/Reportserver?"
for rep in ["/Public/DEP/CCD/SSRS/102_Project", "/Public/DEP/CCD/SSRS/Chapter_102_all"]:
    v = S.get(ROOT + rep + "&rs:Command=Render", timeout=120).text
    regions = re.findall(r'<input[^>]*type="checkbox"[^>]*>\s*<label[^>]*>([^<]*)</label>', v)
    vals = re.findall(r'value="(\d{3,})"', v)
    print("\n=====", rep, "\n  region labels:", [html.unescape(x) for x in regions][:10], "numeric values:", vals[:15])
    for begin, end in [("7/1/2026", "9/30/2026"), ("2026-07-01", "2026-09-30")]:
        tries = [f"&P_COUNTY=1&P_STATE_IND=1&P_BEGIN_DATE={begin}&P_END_DATE={end}"]
        tries += [t + "".join(f"&P_ORG_SEQ_NUM={x}" for x in vals[:7]) for t in tries]
        for q in tries:
            e = S.get(ROOT + rep + q + "&rs:Format=CSV", timeout=300)
            t = e.content.decode("utf-8-sig", "ignore")
            if e.status_code != 200:
                m = re.search(r"<li>(.*?)</li>", t, re.S); print("  ", q[:110], "->", e.status_code, html.unescape(re.sub('<[^>]+>', '', m.group(1)))[:200] if m else ""); continue
            rows = list(csv.reader(io.StringIO(t)))
            print("  ", q[:110], "-> OK", len(rows), "rows; header", rows[0][:25] if rows else None)
            for x in rows[1:6]: print("     ", x[:25])
            break
