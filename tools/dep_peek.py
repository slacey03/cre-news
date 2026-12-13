"""Probe: read eCode360's embedded document data for Erie (read-only)."""
import re, sys, html, json, requests, collections
sys.path.insert(0, "collectors")
from civicplus import UA
for typ in ["Agendas", "Minutes"]:
    h = html.unescape(requests.get(f"https://ecode360.com/ER3969/documents/{typ}", headers={"User-Agent": UA}, timeout=40).text)
    objs = re.findall(r'\{[^{}]*"origExtension"[^{}]*\}', h)
    print(f"T {typ}: {len(objs)} documents")
    if objs: print("T  example:", objs[0][:400])
    cats = dict(re.findall(r'"id":(\d+),[^{}]*?"title":"([^"]+)"[^{}]*?"typeId"', h))
    docs = [json.loads(o) for o in objs if o.count('"') % 2 == 0][:5000]
    by = collections.Counter()
    zoning = []
    for d in docs:
        c = str(d.get("categoryId")); by[cats.get(c, c)] += 1
        if "Zoning" in cats.get(c, ""): zoning.append(d)
    print("T  by category:", by.most_common(12))
    for d in sorted(zoning, key=lambda d: str(d.get("date") or d.get("documentDate") or ""), reverse=True)[:6]: print("T  zoning:", {k: d[k] for k in list(d)[:10]})
