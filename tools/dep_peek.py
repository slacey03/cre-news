"""Probe: test-collect Ross Township (Monroe) with its new pages (writes only to the runner's data dir)."""
import sys, json, os
sys.path.insert(0, "collectors")
import pagewatch
site = [x for x in pagewatch.SITES if x[0] == "ross-monroe"][0]
print("pages:", [p[0] for p in site[3]])
new = pagewatch.collect(site)
docs = json.load(open("data/ross-monroe/documents.json"))
print("new:", new if isinstance(new, int) else len(new or []), "total docs:", len(docs))
for d in sorted(docs, key=lambda d: d.get("date") or "", reverse=True)[:15]:
    print("  ", d.get("date"), d.get("board"), (d.get("title") or "")[:60], (d.get("url") or "")[:110])
