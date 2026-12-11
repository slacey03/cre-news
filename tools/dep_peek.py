import sys, re, collections
sys.path.insert(0, "tools")
from db import connect
c = connect()
def plat(url, sp):
    u = (url or "") + " " + (sp or "")
    for name, rx in [("civicplus", r"/AgendaCenter/"), ("civicclerk", r"civicclerk"), ("legistar", r"legistar"), ("boarddocs", r"boarddocs"),
                     ("escribe", r"escribemeetings"), ("granicus", r"granicus"), ("civicweb", r"civicweb"), ("municode", r"municode"),
                     ("primegov", r"primegov"), ("revize", r"revize"), ("laserfiche", r"laserfiche|weblink"), ("documentcenter", r"DocumentCenter"),
                     ("wordpress", r"wp-content"), ("lvpc", r"lvpc"), ("bcpc", r"bcpc|berks")]:
        if re.search(rx, u, re.I): return name
    return "other"
rows = c.execute("""select d.id, d.municipality_key, d.county, d.url, d.source_page, d.kind, pd.status, coalesce(pd.sheets,0),
    exists (select 1 from projects p where p.document_id = d.id)
    from documents d left join plan_docs pd on pd.document_id = d.id where d.meeting_date >= current_date - 730""").fetchall()
agg = collections.defaultdict(lambda: dict(docs=0, towns=set(), checked=0, withplans=0, linked=0, packet=0))
lv = collections.defaultdict(set)
for i, mk, cty, url, sp, kind, st, sh, linked in rows:
    p = plat(url, sp); a = agg[p]
    a["docs"] += 1; a["towns"].add(mk); a["linked"] += linked
    if st: a["checked"] += 1
    if sh: a["withplans"] += 1
    if "packet=true" in (url or ""): a["packet"] += 1
    if cty in ("Lehigh", "Northampton", "Lehigh/Northampton"): lv[p].add(mk)
for p, a in sorted(agg.items(), key=lambda x: -len(x[1]["towns"])):
    print("PLAT", p, "towns", len(a["towns"]), "docs", a["docs"], "linked", a["linked"], "checked", a["checked"], "withplans", a["withplans"], "packet_urls", a["packet"])
print("LV", {p: len(v) for p, v in lv.items()})
for p in ("civicplus", "civicclerk", "boarddocs", "escribe", "legistar", "other", "documentcenter", "wordpress"):
    ex = [r for r in rows if plat(r[3], r[4]) == p][:3]
    for r in ex: print("EX", p, r[1], (r[3] or "")[:110], "|", (r[4] or "")[:90])
