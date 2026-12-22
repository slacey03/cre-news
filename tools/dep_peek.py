"""Probe (read-only): most active companies (applicant or owner), last 12 months, companies only."""
import os, sys, re, json, collections
sys.path.insert(0, os.path.dirname(__file__))
from db import connect
c = connect()
rows = c.execute("""select p.id, p.county, p.status, p.category, p.applicant, p.owner, pp.data
                    from pipeline p left join project_parties pp on pp.pipeline_id = p.id
                    where p.last_seen >= current_date - 365 and p.last_seen <= current_date""").fetchall()
BIZ = re.compile(r"\b(llc|l\.l\.c|inc|incorporated|lp|l\.p|llp|corp|corporation|company|co\.|group|partners|partnership|properties|"
                 r"development|developers?|holdings|realty|associates|investments?|ventures|enterprises|homes|builders|capital|trust|"
                 r"management|wawa|sheetz|mcdonald|dollar general|aldi|lidl|chick|starbucks|walmart|target|cvs|walgreens|turkey hill|royal farms|giant|weis)\b", re.I)
GOV = re.compile(r"\b(township|borough|city of|county|school district|authority|commonwealth|department|penndot|municipal|water company|sewer)\b", re.I)
def norm(n):
    n = re.sub(r"\s+c/o\s+.*$", "", n, flags=re.I)
    k = re.sub(r"[^a-z0-9 ]", " ", n.lower())
    k = re.sub(r"\b(llc|l l c|inc|incorporated|lp|l p|llp|corp|corporation|co|company|the)\b", " ", k)
    return re.sub(r"\s+", " ", k).strip()
agg = collections.defaultdict(lambda: {"names": collections.Counter(), "ids": set(), "counties": set(), "roles": collections.Counter(), "cats": collections.Counter(), "active": set()})
for pid, county, status, cat, app, own, data in rows:
    d = data or {}
    cand = []
    for role, v in (("applicant", (d.get("applicant") or {}).get("name") if isinstance(d.get("applicant"), dict) else None),
                    ("owner", (d.get("owner") or {}).get("name") if isinstance(d.get("owner"), dict) else None),
                    ("applicant", app), ("owner", own)):
        if v and BIZ.search(v) and not GOV.search(v) and len(v) < 90:
            cand.append((role, v.strip()))
    seen = set()
    for role, v in cand:
        k = norm(v)
        if not k or k in seen: continue
        seen.add(k); a = agg[k]
        a["names"][v] += 1; a["ids"].add(pid); a["roles"][role] += 1; a["cats"][cat] += 1
        for cc in str(county or "").split("/"):
            if cc.strip(): a["counties"].add(cc.strip())
        if status not in ("approved", "denied", "withdrawn", "dead", "built"): a["active"].add(pid)
top = sorted(agg.items(), key=lambda kv: (-len(kv[1]["ids"]), kv[0]))[:40]
print("T total_companies", len(agg), "projects_scanned", len(rows))
for k, a in top:
    print("T ROW " + json.dumps([a["names"].most_common(1)[0][0], len(a["ids"]), len(a["active"]), len(a["counties"]),
          ", ".join(sorted(a["counties"]))[:80], a["roles"].most_common(1)[0][0], ", ".join(x for x, _ in a["cats"].most_common(2))]))
print("T statuses", c.execute("select status, count(*) from pipeline where last_seen >= current_date-365 group by 1 order by 2 desc").fetchall())
