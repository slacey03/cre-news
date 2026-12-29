"""Probe: test new plan pages (Kennett, Middle Smithfield)."""
import sys, os, json
sys.path.insert(0, "collectors")
os.environ.setdefault("LOOKBACK_DAYS", "190")
import pagewatch
for key in ["kennett-chester-plans", "middle-smithfield-monroe-plans"]:
    site = next(x for x in pagewatch.SITES if x[0] == key)
    print("SAVED", key, pagewatch.collect(site))
    p = os.path.join("data", key, "documents.json")
    if os.path.exists(p):
        j = json.load(open(p))
        j = j.get("documents", j) if isinstance(j, dict) else j
        for d in (j.values() if isinstance(j, dict) else j):
            if isinstance(d, dict): print("DOC", key, d.get("meeting_date"), d.get("pages"), d.get("title"), d.get("url"))
