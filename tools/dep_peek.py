"""Mockup data: Q3 2026 Chapter 102 county totals (all counties) and a sample of recent construction-related DEP filings."""
import csv, io, re, json, collections, requests
UA = "ZoningTrack/0.1 (+https://zoningtrack.com; public-records collector)"
S = requests.Session(); S.headers["User-Agent"] = UA
ROOT = "http://cedatareporting.pa.gov/Reportserver?"
REG = ["155", "162", "181", "196", "229", "580"]
def ch102(b, e):
    q = "".join(f"&P_ORG_SEQ_NUM={x}" for x in REG) + f"&P_COUNTY:isnull=true&P_STATE_IND:isnull=true&P_BEGIN_DATE={b}&P_END_DATE={e}"
    t = S.get(ROOT + "/Public/DEP/CCD/SSRS/Chapter_102_all" + q + "&rs:Format=CSV", timeout=300).content.decode("utf-8-sig", "ignore")
    rows = list(csv.DictReader(io.StringIO(t))); agg = collections.defaultdict(lambda: collections.Counter())
    num = lambda v: float(re.sub(r"[^\d.]", "", v or "0") or 0)
    for r in rows:
        a = agg[r["COUNTY"]]
        for k in ("PAG_02_GENERAL_PERMITS", "NPDES_INDIVIDUAL_PERMITS", "TOTAL_DISTURBED_ACRES", "TOTAL_PROJECT_ACRES", "INITIAL_PLAN_REVIEWS"):
            a[k] += num(r.get(k))
    return agg
cur, prev = ch102("2026-07-01", "2026-09-30"), ch102("2025-07-01", "2025-09-30")
out = {c: dict(cur[c], prev_pag02=prev.get(c, {}).get("PAG_02_GENERAL_PERMITS", 0), prev_acres=prev.get(c, {}).get("TOTAL_DISTURBED_ACRES", 0)) for c in cur}
print("CH102 " + json.dumps(out))
rep = lambda n: list(csv.DictReader(io.StringIO(S.get(ROOT + "/Public/DEP/CW/SSRS/" + n + "&rs:Format=CSV", timeout=300).content.decode("utf-8-sig", "ignore"))))
apps = [r for r in rep("WMS_Applications_NOIS") if "102" in r["AUTH_TYPE"]]
fin = [r for r in rep("WMS_Final_NPDES_WQM_Actions") if "102" in r["PERMIT_TYPE"]]
keep = lambda r: {k: v for k, v in r.items() if k not in ("APPLICANT_PHONE", "APPLICANT_EMAIL", "PERMITTEE_PHONE", "PERMITTEE_EMAIL", "APPLICANT_CONTACT", "PERMITTEE_CONTACT")}
print("APPS " + json.dumps([keep(r) for r in apps]))
print("FINAL " + json.dumps([keep(r) for r in fin]))
